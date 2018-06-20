#include "Manager.h"
#include "Options.h"
#include "platform/Log.h"
#include "Notification.h"

#include "Driver.h"
#include "Node.h"
#include "value_classes/ValueStore.h"
#include "value_classes/Value.h"
#include "value_classes/ValueBool.h"
#include "Defs.h"

extern "C"
{
#include <stdlib.h>
#include <unistd.h>
#include <pthread.h>

#include <libubox/blobmsg.h>
#include <libubox/blobmsg_json.h>
#include <libubox/uloop.h>
#include <libubox/ustream.h>
#include <libubox/utils.h>
#include <libubus.h>
}

static struct ubus_context *ctx = NULL;
static struct blob_buf bb;;
static struct ubus_method *jobj_methods;
static struct ubus_object_type jobj_type;
static struct ubus_object *jobj;


#define LOG_FILE "/tmp/zwaveConsole.txt"

using namespace OpenZWave;

typedef struct {
  uint32          m_homeId;
  uint8           m_nodeId;
  list<ValueID>   m_values;
} NodeInfo;

static uint32 g_homeId;
static list<NodeInfo*> g_nodes;
static pthread_mutex_t g_criticalSection;
static pthread_cond_t  initCond  = PTHREAD_COND_INITIALIZER;
static pthread_mutex_t initMutex = PTHREAD_MUTEX_INITIALIZER;

void _Log(const char *format, ...) {
   va_list args;
   //FILE *fp=fopen(LOG_FILE,"a+");
   va_start(args, format);
   //vfprintf(fp, format, args);
   vprintf(format, args);
   va_end(args);
   //fclose(fp);
}


string getValue(ValueID value) {
  int intValue;
  bool boolValue;
  uint8 byteValue;
  string strValue;
  
  int16 shortValue;
  char charValue[1024];

  switch(value.GetType()) {
    case ValueID::ValueType_Int:
      Manager::Get()->GetValueAsInt(value,&intValue);
      snprintf(charValue,1024,"%i",intValue);
      break;
    case ValueID::ValueType_Bool:
      Manager::Get()->GetValueAsBool(value,&boolValue);
      snprintf(charValue,1024,"%i",boolValue);
      break;
    case ValueID::ValueType_Byte:
      Manager::Get()->GetValueAsByte(value,&byteValue);
      snprintf(charValue,1024,"%i",byteValue);
      break;
    case ValueID::ValueType_Short:
      Manager::Get()->GetValueAsShort(value,&shortValue);
      snprintf(charValue,1024,"%i",shortValue);
      break;
    case ValueID::ValueType_List:
    case ValueID::ValueType_String: 
    case ValueID::ValueType_Decimal:
      Manager::Get()->GetValueAsString(value,&strValue);
      return strValue;
      break;
    default:
      sprintf(charValue,"?? %d",value.GetType());
      break;
  } return string(charValue,strlen(charValue));
}

NodeInfo* GetNodeInfo(int homeId,int nodeId) {
  for(list<NodeInfo*>::iterator it = g_nodes.begin(); it!=g_nodes.end(); ++it ) {
    NodeInfo* nodeInfo = *it;
    if ((nodeInfo->m_homeId==homeId)&&(nodeInfo->m_nodeId==nodeId))
      return nodeInfo;
    } return NULL;
}

NodeInfo* GetNodeInfo(Notification const* _notification) {
  uint32 const homeId = _notification->GetHomeId();
  uint8 const nodeId = _notification->GetNodeId();

  for(list<NodeInfo*>::iterator it = g_nodes.begin(); it!=g_nodes.end(); ++it) {
    NodeInfo* nodeInfo = *it;
    if ((nodeInfo->m_homeId==homeId)&&(nodeInfo->m_nodeId==nodeId))
      return nodeInfo;
  } return NULL;
} 

ValueID GetValueID(NodeInfo* nodeInfo,uint8 commandClassID,int index) {
  for( list<ValueID>::iterator it = nodeInfo->m_values.begin(); it!=nodeInfo->m_values.end(); ++it) {
    ValueID vid = *it;
    if (vid.GetCommandClassId() == commandClassID &&
        vid.GetIndex() == index ) return vid;
  } //_Log("ClassID 0x%02X / Index: %d\n",commandClassID,index);
    throw std::invalid_argument("ClassID doesn't exist");
}

void displayNodeDetails() {
  _Log("--- Dumping HomeID [%u]\n",g_homeId);
  for(list<NodeInfo*>::iterator it = g_nodes.begin(); it!=g_nodes.end(); ++it) {

    NodeInfo* nodeInfo = *it;
    _Log("-- NodeID [%03d] %s\n",nodeInfo->m_nodeId,
                                   Manager::Get()->GetNodeType(g_homeId,nodeInfo->m_nodeId).c_str());
 
    for(list<ValueID>::iterator it2 = nodeInfo->m_values.begin(); it2!=nodeInfo->m_values.end(); ++it2) {
      ValueID v = *it2;
      _Log("Class: 0x%02X - %02d ",v.GetCommandClassId(),v.GetIndex());
      _Log("%31s", Manager::Get()->GetValueLabel(v).c_str());
      _Log(" %7s%-10s",getValue(v).c_str(),Manager::Get()->GetValueUnits(v).c_str());
      if (!Manager::Get()->IsValueReadOnly(v))
        _Log("  [%d - %d]\n", Manager::Get()->GetValueMin(v),Manager::Get()->GetValueMax(v));
      else _Log(" [RO]\n");
   }}

  uint8 byteValue = (uint8)8; //33;
  try {
    ValueID v=GetValueID(GetNodeInfo(g_homeId,02),0x70,5);
    string label=Manager::Get()->GetValueLabel(v);
    if ((label.length()!=0)&&(atoi(getValue(v).c_str())==0)) {
       _Log("Updating Unit....\n");

       _Log("  Class: 0x%02X - %02d ",v.GetCommandClassId(),v.GetIndex());
       _Log("[%s]\n", Manager::Get()->GetValueLabel(v).c_str());
       _Log("  Setting new value... %d\n",Manager::Get()->SetValue(v,byteValue));
  }} catch( const std::invalid_argument& e ) {}
}

// UBUS: GetData()
int getHumidity() {
  //_Log("\n--- Getting Humidity\n"); 
  try {
    ValueID v=GetValueID(GetNodeInfo(g_homeId,02),0x31,5);
   string label=Manager::Get()->GetValueLabel(v);
   // _Log(">>> %s %s\n",label.c_str(),getValue(v).c_str());
	return atoi(getValue(v).c_str());
  } catch( const std::invalid_argument& e ) { _Log("Value not yet initialized\n"); return 0;}
}

void OnNotification(Notification const* _notification,void *_context) {
  time_t rawtime;
  struct tm * timeinfo; 
  pthread_mutex_lock(&g_criticalSection);

  ValueID v=_notification->GetValueID();
  switch(_notification->GetType()) {

    case Notification::Type_NodeNew: 
      _Log("Node not in cache [%03d]\n",_notification->GetNodeId());
    break;
  
    case Notification::Type_NodeAdded: {
      NodeInfo* nodeInfo = new NodeInfo();
      nodeInfo->m_homeId = _notification->GetHomeId();
      nodeInfo->m_nodeId = _notification->GetNodeId();
      g_nodes.push_back(nodeInfo);

      if (nodeInfo->m_nodeId==02) {
        try {
  	   ValueID v=GetValueID(GetNodeInfo(nodeInfo->m_homeId,nodeInfo->m_nodeId),0x70,5);
	   _Log("[%s]\n", Manager::Get()->GetValueLabel(v).c_str());
        } catch(const std::invalid_argument& e ) {}
      }

      } break;

    case Notification::Type_ValueAdded:
      if (NodeInfo* nodeInfo=GetNodeInfo(_notification))
        nodeInfo->m_values.push_back(_notification->GetValueID());
	_Log("Value Added %s\n", Manager::Get()->GetValueLabel(_notification->GetValueID()).c_str());
      break;

    case Notification::Type_ValueChanged: {
	// UBUS Event
	if(v.GetCommandClassId() == 0x31 && v.GetIndex() == 5) {
		char data[128];
		sprintf(data, "ubus send zwave '{ \"humidity\" : %d }'", getHumidity());
		system(data);
	}
      if (NodeInfo* nodeInfo=GetNodeInfo( _notification ))
        nodeInfo = nodeInfo;

      time(&rawtime);
      _Log("%s",asctime (localtime(&rawtime)));
      _Log(" [ClassID: 0x%02X / Index: %02d]\n", v.GetCommandClassId(), v.GetIndex());
      _Log(" %s", Manager::Get()->GetValueLabel(v).c_str());
      _Log(" %s%s\n",getValue(v).c_str(),Manager::Get()->GetValueUnits(v).c_str());
      } break;

    // Controller commands
    case Notification::Type_ControllerCommand: {
      Driver::ControllerState state=(Driver::ControllerState)_notification->GetEvent();
      _Log("Controller state: %02d [Normal,Starting,Cancel,Error,Waiting,Sleeping,InProgress,Completed,Failed]\n",state);
      
      } break;
    case Notification::Type_Notification:
      switch (_notification->GetNotification()) {
        case Notification::Code_Dead:
          _Log(">> Node is presumed dead\n"); break;
        case Notification::Code_Alive:
          _Log(">> Node is revived\n"); break;
        case Notification::Code_Awake:
          //_Log(">> Sleeping node wakes up\n");
          break; 
        case Notification::Code_Sleep:
          //_Log(">> Node goes to sleep\n");
          break;
        case Notification::Code_Timeout:
          _Log(">> Timeout will send a notification\n"); break;
        case Notification::Code_MsgComplete:
          _Log(">> Completed messages\n"); break;
        case Notification::Code_NoOperation:
          _Log(">> NoOP message sent completion\n"); break;
        default: _Log(">> ???\n"); break;
      } break;

    // Driver init
    case Notification::Type_DriverReady:
      g_homeId=_notification->GetHomeId();
      break;
    case Notification::Type_DriverFailed:
      _Log("Failed\n");
      pthread_cond_broadcast(&initCond);
      break;

    // Scanning init [End]
    case Notification::Type_AwakeNodesQueried:
    case Notification::Type_AllNodesQueried:
    case Notification::Type_AllNodesQueriedSomeDead:
      _Log("Done\n\n");
      //displayNodeDetails();
      getHumidity();
      pthread_cond_broadcast(&initCond);
      break;

    // Passthrough notifications
    case Notification::Type_Group:
      // The associations for the node have changed
    case Notification::Type_NodeNaming:
      // One of the node names has changed (name, manufacturer, product)
    case Notification::Type_NodeProtocolInfo:
      // Basic node information has been received
    case Notification::Type_NodeQueriesComplete:
      // All the initialization queries on a node have been completed
    case Notification::Type_EssentialNodeQueriesComplete:
      // The queries on a node that are essential to its operation have been complete
      break;

    default:
      _Log("[?? %d] ",_notification->GetType());
      break;
  } pthread_mutex_unlock( &g_criticalSection );


}

int
zwave_get_data(struct ubus_context *ctx, struct ubus_object *obj,
		  struct ubus_request_data *req, const char *method,
		  struct blob_attr *msg)
{
	int hum;

	hum = getHumidity();

	blob_buf_init(&bb, 0);
	blobmsg_add_u32(&bb, "temperature", 60);
	blobmsg_add_u32(&bb, "humidity", hum);

	ubus_send_reply(ctx, req, bb.head);
	return 0;
}

//static int zwave_ubus_event(struct ubus_context *ctx, char *message)
//{
//	static struct blob_buf b;
//	char event[32];
//	char data[128];
//	printf("SEND EVENT %s\n", message);

//	sscanf(message, "%s '%[^\n]s'", event, data);

//	blob_buf_init(&b, 0);

//	if (!blobmsg_add_json_from_string(&b, data)) {
//		fprintf(stderr, "Failed to parse message data: %s\n", data);
//		return -1;
//	}

//	return ubus_send_event(ctx, event, b.head);
//}

static void ubus_init()
{
// UBUS Variables
	uloop_init();
	ctx = ubus_connect(NULL);
	if (!ctx) {
		fprintf(stderr, "Failed to connect to ubus\n");
		return;
	}

	ubus_add_uloop(ctx);

	jobj = (struct ubus_object*)malloc(sizeof(struct ubus_object));
	jobj_methods = (struct ubus_method*)malloc(sizeof(struct ubus_method));

	jobj_methods[0].name = "status";
	jobj_methods[0].handler = zwave_get_data;

	jobj_type.name = "zwave";
	jobj_type.id = 0;
	jobj_type.n_methods = 1;
	jobj_type.methods = jobj_methods;

	jobj->name      = "zwave";
	jobj->methods	= jobj_methods;
	jobj->n_methods = 1;
	jobj->type = &jobj_type;

	int ret = ubus_add_object(ctx, jobj);

	printf("ADDOBJ as %08x\n", ctx->local_id);

	if (ret != 0)
		printf("Failed to publish object zwave: %s\n", ubus_strerror(ret));
	else
		printf("zwave object is added\n");
}

int main(int argc, char* argv[]) {
	ubus_init();
  string port = "/dev/ttyACM0";
  pthread_mutexattr_t mutexattr;

  pthread_mutexattr_init ( &mutexattr );
  pthread_mutexattr_settype( &mutexattr, PTHREAD_MUTEX_RECURSIVE );
  pthread_mutex_init( &g_criticalSection, &mutexattr );
  pthread_mutexattr_destroy( &mutexattr );

  pthread_mutex_lock( &initMutex );

  unlink(LOG_FILE);
  _Log("OpenZWave Version %s\n", Manager::getVersionAsString().c_str());
  Options::Create( "/etc/openzwave/", "/tmp", "" );
  Options::Get()->AddOptionInt( "SaveLogLevel", LogLevel_Detail );
  Options::Get()->AddOptionInt( "QueueLogLevel", LogLevel_Debug );
  Options::Get()->AddOptionInt( "DumpTrigger", LogLevel_Error );
  Options::Get()->AddOptionInt( "PollInterval", 500 );
  Options::Get()->AddOptionBool( "IntervalBetweenPolls", true );
  Options::Get()->AddOptionBool( "ValidateValueChanges", true);
  Options::Get()->AddOptionBool( "ConsoleOutput", false );
  Options::Get()->Lock();

  try {
  _Log("Scanning ZWave network... \n"); fflush(stdout);
  Manager::Create();
  Manager::Get()->AddWatcher(OnNotification,NULL);
  Manager::Get()->AddDriver(port);

  // Release the critical section
  pthread_cond_wait( &initCond, &initMutex );

  // UBUS: uloop();

  } catch(const std::invalid_argument& e) {}

	printf("UBUS INIT\n");
	uloop_run();
	ubus_free(ctx);
	printf("UBUS INIT DONE\n");


  _Log("\nStopping the stack...\n");
  Manager::Get()->RemoveDriver(port);
  Manager::Get()->RemoveWatcher(OnNotification,NULL);
  Manager::Destroy();
  Options::Destroy();
  pthread_mutex_destroy(&g_criticalSection);
  return 0;
}
