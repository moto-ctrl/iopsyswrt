#!/bin/bash

pushd ~/git/iopsys/
	./iop compile onboardingd $1
	
	pushd ~/git/iopsys/bin/packages/arm_xscale/feed_inteno_packages
		scp onboardingd_0.1_arm_xscale.ipk root@192.168.1.1:/tmp/
		ssh root@192.168.1.1 "opkg --force-reinstall install /tmp/onboardingd_0.1_arm_xscale.ipk"
		ssh root@192.168.1.1 "/etc/init.d/log restart"
		ssh root@192.168.1.1 "/etc/init.d/onboarding restart"
		#ssh root@192.168.1.1 "ubus call onboarding.watcher set_configurations '{\"loglevel\":0 }'"
	popd
popd
