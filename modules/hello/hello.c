#include <linux/module.h>
#include <linux/init.h>
#include <linux/moduleparam.h>

static char *name = "world";
static int  count = 1;

module_param(name,  charp, 0444);
module_param(count, int,   0444);
MODULE_PARM_DESC(name,  "Name to greet");
MODULE_PARM_DESC(count, "How many times to print");

static int __init hello_init(void)
{
    int i;
    for (i = 0; i < count; i++)
        pr_info("hello: hello, %s!\n", name);
    return 0;
}

static void __exit hello_exit(void)
{
    pr_info("hello: goodbye, %s!\n", name);
}

module_init(hello_init);
module_exit(hello_exit);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Milad");
MODULE_DESCRIPTION("Minimal hello module for NanoPi NEO Plus2");
