# Include GNU Build ID to easily match coredumps or unstripped binaries
# to their unstripped counterparts
TARGET_CFLAGS += -Wl,--build-id

