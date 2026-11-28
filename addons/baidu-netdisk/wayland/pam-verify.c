#define _GNU_SOURCE
#include <crypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(void) {
    char username[40], stored[144], password[513] = {0};
    const char *user = getenv("PAM_USER");
    if (!user)
        return 1;
    FILE *f = fopen("/run/selkies-shared/credential", "re");
    if (!f)
        return 1;
    if (!fgets(username, sizeof username, f) || !fgets(stored, sizeof stored, f)) {
        fclose(f);
        return 1;
    }
    fclose(f);
    username[strcspn(username, "\n")] = 0;
    stored[strcspn(stored, "\n")] = 0;
    if (strcmp(user, username) != 0 || strncmp(stored, "$6$", 3) != 0)
        return 1;
    ssize_t n = 0, got;
    while (n < (ssize_t)sizeof password &&
           (got = read(STDIN_FILENO, password + n, sizeof password - n)) > 0)
        n += got;
    if (n <= 0 || n >= (ssize_t)sizeof password)
        return 1;
    // pam_exec writes a NUL-terminated token on supported PAM releases.
    if (password[n-1] == '\0')
        n--;
    if (!n || memchr(password, '\0', (size_t)n))
        return 1;
    password[n] = 0;
    const char *test = crypt(password, stored);
    explicit_bzero(password, sizeof password);
    if (!test || strlen(test) != strlen(stored))
        return 1;
    unsigned diff = 0;
    for (size_t i = 0; stored[i]; i++)
        diff |= (unsigned char)stored[i] ^ (unsigned char)test[i];
    return diff != 0;
}
