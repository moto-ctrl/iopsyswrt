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

def access_level = ""
echo "1. access_level_$access_level"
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

	for (String board : boards) {

		stage (" ${board} genconfig") {
			echo "genconfig ${board}"
			sh "./iop genconfig -c ${board}"
		}

		/*
		  If this is not the same broadcom profile as last compile we have to clean the
		  bcmkernel package, if there is no bcmkernel package just ignore the error.
		*/
		def current_profile = sh (script: 'sed -n \'s/^CONFIG_BCM_KERNEL_PROFILE="\\(.*\\)"/\\1/p\' .config' ,returnStdout: true ).trim()

		if (brcm_last_profile.length() > 0 ){
			if (brcm_last_profile != current_profile ){
				echo "Doing bcmkernel clean as brcm_last_profile=${brcm_last_profile} and current_profile=${current_profile}"
				try {sh 'make package/feeds/feed_inteno_broadcom/bcmkernel/clean' } catch (error){}
			}
		}
		brcm_last_profile = current_profile

		/* Also do a "make clean" if the arch is different from previous compile */
		def current_arch = sh (script: 'sed -n \'s/^CONFIG_ARCH="\\(.*\\)"/\\1/p\' .config' ,returnStdout: true ).trim()

		if (last_arch.length() > 0 ){
			if (last_arch != current_arch ){
				echo "Doing clean as last_arch=${last_arch} and current_arch=${current_arch}"
				sh 'make clean'
			}
		}
		last_arch = current_arch



		stage (" ${board} Download") {
			echo "make download"
			sh 'make download V=s'
		}

		stage ("${board} Tools") {
			echo "make tools"
			sh "make -j $node_cpus tools/install"
		}

		stage ("${board} Toolchain") {
			echo "make toolchain"
			sh "make -j $node_cpus toolchain/install"
		}

		stage ("${board} Build") {
			echo "make "

			if ( params.Clean_Method == "Clean" ){
				echo "Doing a make clean"
				sh "make clean"
			}

			try {
				if ( Verbose_build ){
					sh "make -j$node_cpus V=s"
				}else{
					sh "make -j$node_cpus"
				}
			} /* if build fail rebuild non parallel and with verbose output */
			catch(error){
				sh 'make -j1 V=s'
			}
		}

		stage ("${board} Result") {
			def target = sh (script: 'sed -n \'s/^CONFIG_TARGET_BOARD="\\(.*\\)"/\\1/p\' .config', returnStdout: true ).trim()

			def iopsys_version = sh (script: 'grep CONFIG_TARGET_VERSION= .config | cut -d \'=\' -f2 | tr -d \'"\' | \
				head -c 1', returnStdout: true).trim()

			access_level = sh (script: 'git remote -v | grep -q http && echo public || \
				echo private', returnStdout: true).trim()
                        
                        echo "2. access_level_$access_level"
			
                        filename = board.toUpperCase()
			dirname =  board.toUpperCase()

			def sw_user = SOFTWARE_UPLOAD_PATH.split("@")[0]
			def sw_host = SOFTWARE_UPLOAD_PATH.split("@")[1].split(":")[0]
			def sw_path = SOFTWARE_UPLOAD_PATH.split("@")[1].split(":")[1]

			def pkg_user = PACKAGE_UPLOAD_PATH.split("@")[0]
			def pkg_host = PACKAGE_UPLOAD_PATH.split("@")[1].split(":")[0]
			def pkg_path = PACKAGE_UPLOAD_PATH.split("@")[1].split(":")[1]

			/* If a private build copy images to software repository */
			if ( access_level == "private" ) {

				echo "Create the folder for the new image(s)"
				echo "sh ssh ${sw_user}@${sw_host} mkdir -p ${sw_path}/${build_type}/IOP${iopsys_version}/${dirname}"

				def img_upload_path = "${SOFTWARE_UPLOAD_PATH}/${build_type}/IOP${iopsys_version}/${dirname}/"
				/* firmware file */
				echo "Uploading the image(s) to ${img_upload_path}"
				if ( iopsys_version == "4" ) {
					echo "sh scp ./bin/targets/${target}/generic/${filename}* ${img_upload_path}"
				} else if ( iopsys_version == "3" ) {
					echo "sh scp ./bin/${target}/${filename}* ${img_upload_path}"
				}

				/* packages if type is alpha || beta || rc || release */
				if ( build_type == "ALPHA" || build_type == "BETA" || build_type == "RC" || build_type == "RELEASE" ) {

					/* $folder_name is the name of the current release (major.minor.maintenance[TYPE]) */
					def folder_name = sh (script: 'grep CONFIG_TARGET_VERSION= .config | cut -d \'=\' -f2 | tr -d \'"\'',
							returnStdout: true).trim()

					echo "Create folder to upload packages to"
					echo "sh ssh ${pkg_user}@${pkg_host} mkdir -p ${pkg_path}/${target}/${folder_name}/"

					echo "Upload packages"

					if ( iopsys_version == "4" ) {
						def package_arch = sh (
							script: 'grep CONFIG_TARGET_ARCH_PACKAGES= .config | cut -d \'=\' -f2 | tr -d \'"\'',
							returnStdout: true
						).trim()
                                                
						/* upload generic packages */
						echo "sh scp \$(find bin/packages/${package_arch}/ -name *.ipk) ${PACKAGE_UPLOAD_PATH}/${target}/${folder_name}/"

						/* upload target-specific packages */
						echo "sh scp \$(find bin/targets/${target}/ -name *.ipk) ${PACKAGE_UPLOAD_PATH}/${target}/${folder_name}/"

					} else if ( iopsys_version == "3" ) {
						echo "sh scp \$(find bin/${target}/ -name *.ipk) ${PACKAGE_UPLOAD_PATH}/${target}/${folder_name}/"
					}
				}

			} else {
				/* This are for testing only it's images built from OpenSDK */
				
                                echo "ssh ${sw_user}@${sw_host} mkdir -p ${sw_path}/${build_type}-OPEN/IOP${iopsys_version}/${dirname}"
				echo "scp ./bin/targets/${target}/generic/${filename}* ${SOFTWARE_UPLOAD_PATH}/${build_type}-OPEN/IOP${iopsys_version}/${dirname}/"
			}

			/* Generate tarballs. this should only be done on private NIGTHLY builds */
			if ( build_type == "NIGHTLY"){
				if ( access_level == "private" ) {
					echo "Generating tarballs to public mirror"
					switch( board.toString() ) {
						/* mediatek board */
						case ['ex400', 'sdx_500ap']:
							sh "./iop generate_tarballs -t mediatek"
							sh "make clean"
							break
						/* broadcom board */
						case ['eg300', 'dg301', 'dg301al', 'vg50', 'eg200', 'dg200', 'dg200al', 'dg150', 'dg150v2', 'dg150alv2', 'dg400', 'eg400', 'f104w', 'dg400prime', 'sdx810_rg']:
							sh "./iop generate_tarballs -t broadcom"
							sh "make  package/feeds/feed_inteno_broadcom/bcmkernel/clean"
							break
						/* unknown board */
						default:
							break
					}
				}
			}

			if ( access_level == "public" ) {
			   echo "Copying tarballs to public mirror"
			   /* Copy tar files to mirror but skip tar files with a git commit id. */
		  	   sh 'for file in dl/*; do \
		  	   	  if [ ! $(echo $file | sed -nr \'/-[0-9a-f]{40}.tar.gz/p\') ]; then \
		  	 	  scp -r $file inteno@mirror.inteno.se:/var/www/mirror/; \
			   fi; \
			done'
		   	}

                        echo "3. access_level_$access_level"
			echo "Done"
		}
                        echo "4. access_level_$access_level"
	}
                        echo "5. access_level_$access_level"
}
                        echo "6. access_level_$access_level"

	stage ('Test') {
                        echo "7. access_level_$access_level"
//                def access_level = sh (script: 'git remote -v | grep -q http && echo public || \
// 				echo private', returnStdout: true).trim()

//                def iopsys_version = sh (script: 'grep CONFIG_TARGET_VERSION= .config | cut -d \'=\' -f2 | tr -d \'"\' | \
// 				head -c 1', returnStdout: true).trim()

               echo "starting test"
   //            if ( access_level == "private" ) {
                    
                   // FIXME create testjobs with naming convention below
                   //build job: ' test_01_updateALLsimple_IOP"$iopsys_version"_"$build_type", wait : false
                   // 
                   echo "start test of $build_type, $access_level"
                   if ( build_type == "ALPHA") {
                            build job: 'test_01_updateALLsimple_IOP4_brcm_stage', wait : false
                    }
                    if ( build_type == "BETA") {
                            echo "hepp"
                            //build job: 'test_01_updateALLsimple_IOP4_brcm_stage', wait : false
                    }
                    if ( build_type == "RC") {
                            build job: 'test_01_updateALLsimple_IOP4_brcm_stage', wait : false
                    }
                    if ( build_type == "RELEASE") {
                            build job: ' test_01_updateALLsimple', wait : false
                    }
                    if ( build_type == "NIGHTLY") {
                            build job: 'test_01_updateALLsimple_IOP4_nightly_brcm', wait : false
                    }
               //} //access_level == private
               
//               if ( access_level == "public" ) {
                   // FIXME create testjobs for openSDK
                   //build job: ' test_01_OpenSDK_IOP"$iopsys_version"_"$build_type", wait : false
                   echo "start test OpenSDK"
 //           } //access_level == public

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

