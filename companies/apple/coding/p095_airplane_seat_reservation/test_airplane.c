/* Tests for airplane.c. Run the command in solution.md. */
#undef NDEBUG
#include <assert.h>
#include <stdlib.h>
#include <string.h>

#include "airplane.h"

static int reserve(Airplane *airplane, const char *label, int canMove)
{
    char seat[4] = {0};
    assert(strlen(label) < sizeof seat);
    memcpy(seat, label, strlen(label));
    return reserveSeat(airplane, seat, canMove);
}

static void assertPrinted(const Airplane *airplane, const char *expected)
{
    char text[8192] = {0};
    FILE *out = tmpfile();
    assert(out != NULL);
    writeAirplane(airplane, out);
    rewind(out);
    size_t n = fread(text, 1, sizeof text - 1, out);
    text[n] = '\0';
    fclose(out);
    assert(strcmp(text, expected) == 0);
}

static void testExamples(void)
{
    Airplane *a = createAirplane(5, 8, 2, 6);
    assert(a != NULL);
    assert(reserve(a, "4B", 0) == 0);
    assert(reserve(a, "4B", 0) == -1);
    assert(reserve(a, "4B", 1) == 0);
    assert(reserve(a, "1A", 0) == -1);   /* the moved passenger took 1A */
    assert(reserve(a, "5H", 0) == 0);
    assert(reserve(a, "6A", 1) == -1);
    assert(reserve(a, "4I", 1) == -1);
    freeAirplane(a);

    a = createAirplane(2, 4, 2, 0);
    assert(reserve(a, "1B", 0) == 0);
    assertPrinted(a, "   A B | C D\n 1 . X | . .\n 2 . . | . .\n");
    freeAirplane(a);

    a = createAirplane(1, 2, 1, 0);
    assert(reserve(a, "1A", 0) == 0);
    assert(reserve(a, "1A", 1) == 0);
    assert(reserve(a, "1A", 1) == -1);
    freeAirplane(a);
}

static void testBadInput(void)
{
    const char *bad[] = {"", "A", "1", "0A", "01A", "11A", "99A", "-1A", "+1A", " 1A",
                         "1a", "1D", "1@", "A1", "1AB"};
    Airplane *a = createAirplane(10, 3, 1, 0);
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        assert(reserve(a, bad[i], 0) == -1);
        assert(reserve(a, bad[i], 1) == -1);
    }
    char unterminated[4] = {'1', '0', 'A', 'A'};
    assert(reserveSeat(a, unterminated, 1) == -1);
    assert(reserveSeat(a, NULL, 1) == -1);
    assert(reserve(a, "10C", 0) == 0);
    freeAirplane(a);

    assert(createAirplane(0, 4, 0, 0) == NULL);
    assert(createAirplane(100, 4, 0, 0) == NULL);
    assert(createAirplane(2, 0, 0, 0) == NULL);
    assert(createAirplane(2, 27, 0, 0) == NULL);
    assert(createAirplane(2, 4, -1, 0) == NULL);
    assert(createAirplane(2, 4, 4, 0) == NULL);
    assert(createAirplane(2, 4, 0, -1) == NULL);
    assert(createAirplane(2, 4, 0, 4) == NULL);
    assert(reserve(NULL, "1A", 1) == -1);
    printAirplane(NULL);
    freeAirplane(NULL);

    a = createAirplane(99, 26, 0, 0);
    assert(reserve(a, "99Z", 0) == 0);
    assert(reserve(a, "99Z", 0) == -1);
    freeAirplane(a);
}

static void testRandomAgainstPlainArray(void)
{
    srand(95);
    for (int trial = 0; trial < 500; trial++) {
        int rows = 1 + rand() % 5;
        int seats = 1 + rand() % 6;
        int taken[5][6] = {{0}};
        Airplane *a = createAirplane(rows, seats, 0, 0);
        assert(a != NULL);
        for (int call = 0; call < rows * seats + 5; call++) {
            int r = rand() % (rows + 1);
            int c = rand() % (seats + 1);
            int canMove = rand() % 2;
            char seat[4] = {(char)('1' + r), "ABCDEFG"[c], '\0', '\0'};
            int expected = -1;
            if (r < rows && c < seats) {
                if (!taken[r][c]) {
                    taken[r][c] = 1;
                    expected = 0;
                } else if (canMove) {
                    for (int i = 0; i < rows * seats; i++) {
                        if (!taken[i / seats][i % seats]) {
                            taken[i / seats][i % seats] = 1;
                            expected = 0;
                            break;
                        }
                    }
                }
            }
            assert(reserveSeat(a, seat, canMove) == expected);
        }
        /* The printed grid must show exactly the seats that the plain array holds. */
        char text[512] = {0};
        size_t n = (size_t)snprintf(text, sizeof text, "  ");
        for (int c = 0; c < seats; c++) {
            n += (size_t)snprintf(text + n, sizeof text - n, " %c", "ABCDEF"[c]);
        }
        n += (size_t)snprintf(text + n, sizeof text - n, "\n");
        for (int r = 0; r < rows; r++) {
            n += (size_t)snprintf(text + n, sizeof text - n, "%2d", r + 1);
            for (int c = 0; c < seats; c++) {
                n += (size_t)snprintf(text + n, sizeof text - n, " %c", taken[r][c] ? 'X' : '.');
            }
            n += (size_t)snprintf(text + n, sizeof text - n, "\n");
        }
        assertPrinted(a, text);
        freeAirplane(a);
    }
}

int main(void)
{
    testExamples();
    testBadInput();
    testRandomAgainstPlainArray();
    puts("all C tests passed");
    return 0;
}
