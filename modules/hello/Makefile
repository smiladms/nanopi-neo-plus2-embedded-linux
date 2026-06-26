obj-m := hello.o

KDIR := $(HOME)/embedded-linux-neo/kernel/linux
CROSS := ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-

all:
	$(MAKE) -C $(KDIR) $(CROSS) M=$(PWD) modules

clean:
	$(MAKE) -C $(KDIR) $(CROSS) M=$(PWD) clean
