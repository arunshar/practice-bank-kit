/* p095: airplane seat reservation API. */
#include <stdlib.h>
#include <string.h>

#include "airplane.h"

#define MAX_ROWS 99
#define MAX_SEATS 26
#define LABEL_BYTES 4

static const char LETTERS[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

struct Airplane {
    int rows;
    int seats;
    int isle1;              /* an aisle is drawn after this many seats, 0 for none */
    int isle2;
    int freeSeats;
    int first;              /* every index before this one is taken */
    unsigned char taken[];  /* rows * seats flags, in the same allocation */
};

Airplane *createAirplane(int rows, int seats, int isle1, int isle2)
{
    if (rows < 1 || rows > MAX_ROWS || seats < 1 || seats > MAX_SEATS ||
        isle1 < 0 || isle1 >= seats || isle2 < 0 || isle2 >= seats) {
        return NULL;
    }
    size_t count = (size_t)rows * (size_t)seats;
    /* calloc zeroes the flags, so every seat starts free. */
    Airplane *airplane = calloc(1, sizeof *airplane + count);
    if (airplane == NULL) {
        return NULL;
    }
    airplane->rows = rows;
    airplane->seats = seats;
    airplane->isle1 = isle1;
    airplane->isle2 = isle2;
    airplane->freeSeats = rows * seats;
    return airplane;
}

void freeAirplane(Airplane *airplane)
{
    free(airplane);  /* one allocation, one free. free(NULL) does nothing. */
}

static int isleAfter(const Airplane *airplane, int column)
{
    return column + 1 == airplane->isle1 || column + 1 == airplane->isle2;
}

void writeAirplane(const Airplane *airplane, FILE *out)
{
    if (airplane == NULL || out == NULL) {
        return;
    }
    fputs("  ", out);
    for (int column = 0; column < airplane->seats; column++) {
        fprintf(out, " %c%s", LETTERS[column], isleAfter(airplane, column) ? " |" : "");
    }
    fputc('\n', out);
    for (int row = 0; row < airplane->rows; row++) {
        fprintf(out, "%2d", row + 1);
        for (int column = 0; column < airplane->seats; column++) {
            char mark = airplane->taken[row * airplane->seats + column] ? 'X' : '.';
            fprintf(out, " %c%s", mark, isleAfter(airplane, column) ? " |" : "");
        }
        fputc('\n', out);
    }
}

void printAirplane(Airplane *airplane)
{
    writeAirplane(airplane, stdout);
}

/* Returns the seat index for a label, or -1. It never reads past LABEL_BYTES bytes. */
static int parseSeat(const Airplane *airplane, const char seat[])
{
    const char *end = memchr(seat, '\0', LABEL_BYTES);
    if (end == NULL || end - seat < 2) {
        return -1;
    }
    int length = (int)(end - seat);
    if (seat[0] == '0') {
        return -1;
    }
    int row = 0;
    for (int i = 0; i < length - 1; i++) {
        if (seat[i] < '0' || seat[i] > '9') {  /* digits are contiguous in C */
            return -1;
        }
        row = row * 10 + (seat[i] - '0');
    }
    /* Look the letter up, because C does not promise that letters are contiguous. */
    const char *found = strchr(LETTERS, seat[length - 1]);
    if (found == NULL) {
        return -1;
    }
    int column = (int)(found - LETTERS);
    /* row is at least 1, because there are one or two digits with no leading zero. */
    if (row > airplane->rows || column >= airplane->seats) {
        return -1;
    }
    return (row - 1) * airplane->seats + column;
}

int reserveSeat(Airplane *airplane, char seat[], int canMove)
{
    if (airplane == NULL || seat == NULL) {
        return -1;
    }
    int index = parseSeat(airplane, seat);
    if (index < 0 || airplane->freeSeats == 0) {
        return -1;
    }
    if (airplane->taken[index]) {
        if (!canMove) {
            return -1;
        }
        /* freeSeats > 0, so this loop stops inside the array. */
        while (airplane->taken[airplane->first]) {
            airplane->first++;
        }
        index = airplane->first;
    }
    airplane->taken[index] = 1;
    airplane->freeSeats--;
    return 0;
}
