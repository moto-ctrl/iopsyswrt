CC		= g++
CXXFLAGS	= -Wall -pipe -std=c++98 -fno-rtti -fno-exceptions -Wno-long-long -Wno-deprecated -g -DQCC_OS_LINUX -DQCC_OS_GROUP_POSIX -DQCC_CPU_X86
LIBS		= -lpthread -lstdc++ -lcurl -lm
OBJS		= iotx.o ConfigHandler.o Time.o CumulocityAgent.o ZWaveParser.o JSON.o JSONValue.o #tools.o ubus.o jsp.o
SRCS		= iotx.cpp ConfigHandler.cpp Time.cpp CumulocityAgent.cpp ZWaveParser.cpp JSON.cpp JSONValue.cpp # tools.cc ubus.c jsp.c
LIBSRCS		= 
ISRCS		= 

all: iotx

iotx: ${OBJS}
	${CC} ${LDFLAGS} ${LIBSRCS} -o iotx ${OBJS} ${LIBS}

clean:
	rm -f iotx *.o

