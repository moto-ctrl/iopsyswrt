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
						CUSTOMER


		Clean_Method:	choice.		deleteDir	// "rm -rf ." before git clone
						DistClean	// currently a noop
						SemiClean	// do one make clean before build loop starts. useful for Laundry
						Clean		// this is doing a make clean before the make of every board.
						NoClean


		Parallel_build	bolean

		Verbose_build	bolean

		execute_on_node	string	def	"build_default" // This is the jenkins node names to execute on.

		customer	string	def	""

		email		string	def	"dev_se@inteno.se"
		email_success	boolean def	false		// If true an email will be sent on success to $email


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
		sdx810_ap

		easy350
		easy550
		speedport_smart3
		norrland

*/

/*
   OBS!!!! order is important.

   Boards of a specific architecure HAVE TO be in sequence.

   Try to sort the board list so that boards sharing the same broadcom profile number
   is in sequence to avoid recompile of bcmkernel package

   special boards named stage_XXXX is used to trigger specail handlings.
   ex going from mips to arm target require a full clean of all packages thus a stage_clean is inserted.
*/

broadcom_boards = [
		"dg400","eg400","sdx810_rg","dg400prime","f104w",

		"cg300", "eg300", "dg301", "dg301al", "vg50",
		"eg200", "dg200", "dg200al",
		"dg150",
		"dg150v2",
		"dg150alv2",
]

mediatek_boards = [ "ex400","sdx810_ap"]

intel_boards = [ "easy350", "easy550", "speedport_smart3", "norrland" ]

def all_boards = broadcom_boards + mediatek_boards + intel_boards

/* boards to build */
def boards = get_enabled(all_boards)


echo "enabled boards is $boards"

/********************************************************************************/
/*                                 sanity check input parameters		*/
/********************************************************************************/

/* Sanity check on mandatory parameters, to fail fast */
def params_check = [ "gitrepo", "gitbranch", "build_type" ]
for (String param_check : params_check) {

	if (params["$param_check"] == null || params["$param_check"] == ""){
		error "Pararameter \"$param_check\" needs to be set";
	}else{
		def res=params["$param_check"];
		echo "Parameter $param_check set to [${res}]"
	}
}

/* make sure that no release/alpha/beta/rc/ is built with a tag containing the wrong name */

switch (build_type) {
	case ["ALPHA", "BETA", "RC"]:
		if ( !(gitbranch.contains(build_type)) )
			error "Invalid git branch [$gitbranch]. Only tags containing $build_type is allowed"
		break;
	case "RELEASE":
		if ( !( gitbranch ==~ /^\d+\.\d+\.\d+[A-Z]?$/ ) )
			error "Invalid git branch [$gitbranch]. RELEASE must be built from tag on the form Major.Minor.Maintenance release"
		break;
	default:
		echo "No validation done for build_type $build_type"
		break;
}

/* set default value for email and customer if not set */
if (params.email == null)
	email = "dev_se@inteno.se";

echo "On error an email will be sent to [${email}]"

if (params.customer == null)
	customer = "";

echo "Parameter customer set to [${customer}]"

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
        def access_level=""
        def iopsys_version=""

	// find out how many parallel jobs to run on node.
	// For now just read out how many cpus the node has

	if (Parallel_build) {
		echo "parallel"
		node_cpus = sh(script: "nproc", returnStdout : true).trim() as Integer
	}else{
		node_cpus = 1
		echo "single thread"
	}

	echo "The build will be using ${node_cpus} parallel jobs"

	// Do all the build stuff in stages.
	try{
		our_stages(boards)
                test_stages()

		// Email on success
		if (params.email_success != null && params.email_success) {
			mail (subject: "Jenkins build ${env.JOB_NAME} #${env.BUILD_NUMBER} Done",
			body: "Build URL: ${env.BUILD_URL}.\n\n",
			to: "${email}"
			)
		}

	} catch(error){
		echo "Got error"

		mail (subject: "Jenkins build ${env.JOB_NAME} #${env.BUILD_NUMBER} failed",
		      body: "Build URL: ${env.BUILD_URL}.\n\n",
		      to :"${email}"
		      //to :"kenneth.johansson@inteno.se"
			)
		throw error
	}finally {
	}
}

/********************************************************************************/
/*                                 helper functions                             */
/********************************************************************************/

def patchJuci(){
	def patch = """--- a/scripts/po2js
+++ b/scripts/po2js
@@ -102,7 +102,10 @@ for(var i = 2; i < process.argv.length; i++){
 	var meta = json[""]; 
 	var tbl = {}; 
 	if(meta instanceof Object){
-		result[meta["language"]] = tbl; 
+		if(meta["language"])
+			result[meta["language"]] = tbl;
+		if(meta["Language"])
+			result[meta["Language"]] = tbl;
 	} else {
 		console.error("Missing po header!"); 
 		process.exit(1); 
"""

	def versions_to_patch = ["3.10.0","3.10.1","3.10.2","3.10.3","3.10.4","3.10.5","3.10.6","3.10.7","3.11.0","3.11.1","3.11.2","3.11.3","3.11.4","3.11.5","3.11.6","3.11.7","3.12.0","3.12.1","3.12.2","3.13.0","3.13.1","3.13.2","3.13.3","3.13.4","3.13.5","3.13.6","3.13.7","3.13.8","3.14.0","3.14.1","3.14.2","3.15.0","3.15.1","3.15.2","3.15.3","3.15.4","3.15.5","3.16.0","3.16.1","3.16.2","3.16.3","3.16.4","3.16.5","3.7.0","3.7.1","3.8.0","3.8.1","3.9.0","3.9.1","3.9.2","3.9.3","4.0.0","4.0.1","4.0.2","4.0.3","4.0.4","4.0.5","4.0.6","4.1.0","4.1.2","4.1.3","4.1.4","4.1.5","4.1.6","4.2.0"]

	def parts = gitbranch.tokenize("[A-Za-z.]");
	if(parts.size() < 3){
		return;
	}
	def release = parts[0] + "." + parts[1] + "." + parts[2]
	if(!versions_to_patch.contains(release))
		return;

	def dir = sh (script: 'find feeds/ -mindepth 2 -maxdepth 2 -name juci -type d', returnStdout: true).trim()

	echo "juci folder is ${dir}"

	sh (script: "mkdir -p ${dir}/patches && echo \'${patch}\' > ${dir}/patches/000-fix-po2js.patch")
}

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
		echo "bootstrap"
		sh './iop bootstrap'
	}

	stage ('Feeds') {
		echo "feeds"
		sh './iop feeds_update'
		patchJuci()
	}

	for (String board : boards) {

		stage (" ${board} genconfig") {
			echo "genconfig ${board} ${customer}"
			sh "./iop genconfig -c ${board} ${customer}"
		}

		/*
		  clean the
		  bcmkernel package, if there is no bcmkernel package just ignore the error.
		*/
		echo "Doing bcmkernel clean"
		try {sh 'make package/feeds/broadcom/bcmkernel/clean' } catch (error){}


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

			//if ( params.Clean_Method == "Clean" ){
				echo "Doing a make clean"
				sh "make clean"
			//}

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
			def subtarget = sh (script: 'sed -n \'s/^CONFIG_TARGET_SUBTARGET="\\(.*\\)"/\\1/p\' .config', returnStdout: true ).trim()

			
                        iopsys_version = sh (script: 'grep CONFIG_TARGET_VERSION= .config | cut -d \'=\' -f2 | tr -d \'"\' | \
				head -c 1', returnStdout: true).trim()

			access_level = sh (script: 'git remote -v | grep -q http && echo public || \
				echo private', returnStdout: true).trim()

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

				def mkdir_path = "${sw_path}/${build_type}/IOP${iopsys_version}/${dirname}"
				if ( (customer != "") && (customer != "GNI") ) {
					def customers = customer.split(" ")
					def folder = customers[customers.length -1]
					mkdir_path = "${sw_path}/CUSTOMER/${folder}/${dirname}"
				}

				sh "ssh ${sw_user}@${sw_host} mkdir -p ${mkdir_path}"

				def img_upload_path = "${SOFTWARE_UPLOAD_PATH}/${build_type}/IOP${iopsys_version}/${dirname}/"
				if ( (customer != "") && (customer != "GNI")  ) {
					def customers = customer.split(" ")
					def folder = customers[customers.length -1]
					img_upload_path = "${SOFTWARE_UPLOAD_PATH}/CUSTOMER/${folder}/${dirname}/"
				}
				/* firmware file */
				echo "Uploading the image(s) to ${img_upload_path}"
				if ( iopsys_version == "4" ) {
					sh "scp ./bin/targets/${target}/${subtarget}/${filename}* ${img_upload_path}"
				} else if ( iopsys_version == "3" ) {
					sh "scp ./bin/${target}/${filename}* ${img_upload_path}"
				}

				/* packages if type is alpha || beta || rc || release */
				if ( (customer == ""  || customer == "GNI" ) && (build_type == "ALPHA" || build_type == "BETA" || build_type == "RC" || build_type == "RELEASE" ) ) {

					/* $folder_name is the name of the current release (major.minor.maintenance[TYPE]) */
					def folder_name = sh (script: 'grep CONFIG_TARGET_VERSION= .config | cut -d \'=\' -f2 | tr -d \'"\'',
							returnStdout: true).trim()

					echo "Create folder to upload packages to"
					sh "ssh ${pkg_user}@${pkg_host} mkdir -p ${pkg_path}/${target}/${folder_name}/"

					echo "Upload packages"

					if ( iopsys_version == "4" ) {
						def package_arch = sh (
							script: 'grep CONFIG_TARGET_ARCH_PACKAGES= .config | cut -d \'=\' -f2 | tr -d \'"\'',
							returnStdout: true
						).trim()

						/* upload generic packages */
						sh "scp \$(find bin/packages/${package_arch}/ -name *.ipk) ${PACKAGE_UPLOAD_PATH}/${target}/${folder_name}/"

						/* upload target-specific packages */
						sh "scp \$(find bin/targets/${target}/ -name *.ipk) ${PACKAGE_UPLOAD_PATH}/${target}/${folder_name}/"

					} else if ( iopsys_version == "3" ) {
						sh "scp \$(find bin/${target}/ -name *.ipk) ${PACKAGE_UPLOAD_PATH}/${target}/${folder_name}/"
					}
				}

			} else {
				/* This are for testing only it's images built from OpenSDK */

				def mkdir_path = "${sw_path}/${build_type}-OPEN/IOP${iopsys_version}/${dirname}"
				def img_upload_path = "${SOFTWARE_UPLOAD_PATH}/${build_type}-OPEN/IOP${iopsys_version}/${dirname}/"

				sh "ssh ${sw_user}@${sw_host} mkdir -p ${mkdir_path}"

				/* firmware file */
				echo "Uploading the image(s) to ${img_upload_path}"
				if ( iopsys_version == "4" ) {
					sh "scp ./bin/targets/${target}/generic/${filename}* ${img_upload_path}"
				} else if ( iopsys_version == "3" ) {
					sh "scp ./bin/${target}/${filename}* ${img_upload_path}"
				}
			}

			/* Generate tarballs. this should only be done on private NIGTHLY or private tag builds builds */
			if ( [ "NIGHTLY", "RELEASE", "ALPHA", "BETA", "RC" ].contains(build_type)){
				if ( access_level == "private" ) {
					echo "Generating tarballs to public mirror"
					switch( board.toString() ) {
						/* mediatek board */
						case mediatek_boards:
							sh "./iop generate_tarballs -t mediatek"
							sh "make clean"
							break
						/* broadcom board */
						case broadcom_boards:
							sh "./iop generate_tarballs -t broadcom"
							sh "make  package/feeds/broadcom/bcmkernel/clean"
							break
						/* unknown board */
						default:
							echo "$board is not a valid board no tarballs are Generated"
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

			echo "Done"
		}
	}
}

def test_stages() {
	stage ('Test') {
                echo "starting test"
                if ( access_level == "private" ) {
                    
                   // FIXME create testjobs with naming convention below
                   //build job: ' test_01_updateALLsimple_IOP"$iopsys_version"_"$build_type", wait : false
                   // 
                   echo "start test of $build_type, IOP$iopsys_version access_level_$access_level"
                   if ( build_type == "ALPHA") {
                            if ( iopsys_version == "3" ){  
                                build job: 'test_01_updateALLsimple_IOP3_alpha', wait : false
                            }
                            if ( iopsys_version == "4" ){  
                                build job: 'test_01_updateALLsimple_IOP4_alpha', wait : false
                            }                    
                    }
                    if ( build_type == "BETA") {
                            if ( iopsys_version == "3" ){  
                                build job: 'test_01_updateALLsimple_stage', wait : false
                            }
                            if ( iopsys_version == "4" ){  
                                build job: 'test_01_updateALLsimple_IOP4_brcm_stage', wait : false
                            }                                            
                    }
                    if ( build_type == "RC") {
                            if ( iopsys_version == "3" ){  
                                build job: 'test_01_updateALLsimple_stage', wait : false
                            }
                            if ( iopsys_version == "4" ){  
                                build job: 'test_01_updateALLsimple_IOP4_brcm_stage', wait : false
                            }                    
                    }
                    if ( build_type == "RELEASE") {
                            if ( iopsys_version == "3" ){  
                                build job: 'test_01_updateALLsimple', wait : false
                            }
                            if ( iopsys_version == "4" ){  
                                build job: 'test_01_updateALLsimple_IOP4_release', wait : false
                            }
                    }
                    if ( build_type == "NIGHTLY") {
                        
                        echo "NIGHTLY test jobs triggered from each project"
                    }
               } //access_level == private
               
             if ( access_level == "public" ) {
                   // FIXME create testjobs for openSDK
                   //build job: ' test_01_OpenSDK_IOP"$iopsys_version"_"$build_type", wait : false
                   echo "start test OpenSDK"
                } //access_level == public

	} //stage
	echo "Done testing"
} //test_stages()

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

