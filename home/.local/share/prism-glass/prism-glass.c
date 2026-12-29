// LD_PRELOAD hook: adds glass.css to every Prism window, so the AppImage itself stays unmodified.
// Build: gcc -shared -fPIC -O2 -Wall -o prism-glass.so prism-glass.c
#define _GNU_SOURCE
#include <dlfcn.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

void *webkit_user_content_manager_new(void) {
    void *(*real)(void) = dlsym(RTLD_NEXT, "webkit_user_content_manager_new");
    void *(*sheet_new)(const char *, int, int, const char *const *, const char *const *) =
        dlsym(RTLD_NEXT, "webkit_user_style_sheet_new");
    void (*add)(void *, void *) = dlsym(RTLD_NEXT, "webkit_user_content_manager_add_style_sheet");
    void (*unref)(void *) = dlsym(RTLD_NEXT, "webkit_user_style_sheet_unref");
    void *manager = real();

    char path[PATH_MAX], css[65536];
    const char *home = getenv("HOME");
    snprintf(path, sizeof path, "%s/.local/share/prism-glass/glass.css", home ? home : "");
    FILE *f = fopen(path, "r");
    if (!f || !sheet_new || !add || !unref) {
        fprintf(stderr, "prism-glass: theme not loaded (%s)\n", path);
        if (f) fclose(f);
        return manager;
    }
    css[fread(css, 1, sizeof css - 1, f)] = 0; // shortcut: 64 KiB of CSS, raise the buffer if the theme outgrows it
    fclose(f);

    void *sheet = sheet_new(css, 0 /* all frames */, 0 /* user level */, NULL, NULL);
    add(manager, sheet);
    unref(sheet);
    return manager;
}
