#!groovy
/*
	Jenkins build script.


	Parameters that can be set in jenkins parameter section

		Name		Type		Value
		¯¯¯¯		¯¯¯¯		¯¯¯¯¯
		gitrepo		string
		gitbranch	string

		build_type	string		NIGHTLY
						LAUNDRY
						ALPHA
						BETA
						RC
						RELEASE


		Clean_Method:	choice.		deleteDir	// "rm -rf ." before git clone
						DistClean	// currently a noop
						SemiClean	// do one make clean before build loop starts. useful for Laundry
						Clean		// this is doing a make clean before the make of every board.
						NoClean


		Parallel_build	bolean

		Verbose_build	bolean

		execute_on_node	string	def	"build_default" // This is the jenkins node names to execute on.


         Boards:
		eg300
		dg301
		dg301al
		vg50

		eg200
		dg200
		dg200al

		dg150

		dg150v2
		dg150alv2

		dg400
		eg400
		f104w
		dg400prime
		sdx810_rg

		ex400
		sdx_500ap

*/

/*
   OBS!!!! order is important.

   Boards of a specific architecure HAVE TO be in sequence.

   Try to sort the board list so that boards sharing the same broadcom profile number
   is in sequence to avoid recompile of bcmkernel package

   special boards named stage_XXXX is used to trigger specail handlings.
   ex going from mips to arm target require a full clean of all packages thus a stage_clean is inserted.
*/
def all_boards = [ "cg300", "eg300", "dg301", "dg301al", "vg50",
		   "eg200", "dg200", "dg200al",
		   "dg150",
		   "dg150v2",
		   "dg150alv2",

		   "dg400","eg400","sdx810_rg","dg400prime","f104w",

		   "ex400","sdx_500ap"]

/* boards to build */
def boards = get_enabled(all_boards)

echo "enabled boards is $boards"

/* Sanity check on mandatory parameters, to fail fast */
def params_check = [ "gitrepo", "gitbranch", "build_type" ]
for (String param_check : params_check) {

	if (params."$param_check" == null){
		error "Pararameter \"$param_check\" needs to be set";
	}else{
		def res=params."$param_check"
		echo "Parameter $param_check set to [${res}]"
	}
}

/* Make sure that bolean parameters are actually bolean and not strings */
/* variables to check: Parallel_build , Verbose_build */

if (params.Parallel_build == null){
	Parallel_build = false;
}else {
	if (params.Parallel_build){
		Parallel_build = true;
	}
	else {
		Parallel_build = false;
	}
}
echo "Parameter Parallel_build set to [${Parallel_build}]"

if (params.Verbose_build == null){
	Verbose_build = false;
}else{
	if (params.Verbose_build){
		Verbose_build = true;
	}
	else {
		Verbose_build = false;
	}
}
echo "Parameter Verbose set to [${Verbose_build}]"


if (params.execute_on_node == null){
	execute_on_node = 'build_default';
}
echo "Parameter execute_on_node set to [${execute_on_node}]"


//node('buildserver_17'){
node(execute_on_node){

	// find out how many parallel jobs to run on node.
	// For now just read out how many cpus the node has

	if (Parallel_build) {
		echo "parallel"
		node_cpus = sh(script: "nproc", returnStdout : true).trim() as Integer
	}else{
		node_cpus = 1
		echo "single thread"
	}

	// Do all the build stuff in stages.
	try{
		our_stages(boards)

	} catch(error){
		echo "Got error"

		mail (subject: "Jenkins build ${env.JOB_NAME} #${env.BUILD_NUMBER} failed",
		      body: "Build URL: ${env.BUILD_URL}.\n\n",
		      //to :"dev_se@inteno.se"
		      to :"jens.eriksson@inteno.se"
			)

                throw error
	}finally {
	}
}

/********************************************************************************/
/*                                 helper functions                             */
/********************************************************************************/


/****************************************/
/* Build all the boards                 */
/****************************************/

def our_stages(boards){
	def brcm_last_profile=""
	def last_arch=""


	stage('Initial setup'){

		/* should we start with a clean workspace */
		try {
			if ( params.Clean_Method == "deleteDir" ){
				echo "Deleting working dir"
				deleteDir()
			}else
				echo "Not deleting working dir"
				if ( params.Clean_Method == "SemiClean" ){
					echo "Doing a make clean before build start"
					sh "make clean"
				}

				/* if we do not clean the working dir save the last used profile and arch */
				brcm_last_profile = sh (script: 'sed -n \'s/^CONFIG_BCM_KERNEL_PROFILE="\\(.*\\)"/\\1/p\' .config' ,returnStdout: true ).trim()
				last_arch = sh (script: 'sed -n \'s/^CONFIG_ARCH="\\(.*\\)"/\\1/p\' .config' ,returnStdout: true ).trim()
		} catch(error){}

		try {
			/* This will fail if the working directory is already a git repo */
			echo "Trying to clone ${gitrepo}"
			sh "git clone ${gitrepo} ."
		} catch(error){
			def cur_repo = sh (script: "git remote -v | awk '/fetch/{print\$2}'", returnStdout: true).trim()
			echo "Working directory was already a git repo (${cur_repo}). Presuming that it is correct"
			sh "git fetch --tags --prune"
		}
		echo "checking out git branch or tag (${gitbranch}) in detached HEAD state"
		sh "git checkout \$(git rev-parse ${gitbranch})"

	}

	stage ('Bootstrap') {
/*		echo "bootstrap"
		sh './iop bootstrap'
*/
            
        }

	stage ('Feeds') {
/*		echo "feeds"
		sh './iop feeds_update'
*/
            
        }




        echo "here we shall trigger test depending on build_type"
	stage ('Test') {
		echo "starting test"
                if ( build_type == "ALPHA")
                        echo "build_type=$build_type : start testjob here"
                if ( build_type == "BETA")
                        echo "build_type=$build_type : start testjob here"
                        
                if ( build_type == "RC")
                        echo "build_type=$build_type : start testjob here"
                if ( build_type == "RELEASE")
                        echo "build_type=$build_type : start testjob here"
                if ( build_type == "NIGHTLY")
                        echo "build_type=$build_type : start testjob here"
	}

/* Takes a list of boolean parameters and return the ones that is true in a new list */
/* speacial name stage_* is not checked and just copied over */
def get_enabled(all){
	def boards = [];

	for (String board : all){
		if (board.startsWith("stage_")){
			boards.add("$board")
		}

		if (params."$board"){
			boards.add("$board")
		}
	}
	return boards
}

