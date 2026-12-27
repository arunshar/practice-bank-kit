/* p095: airplane seat reservation API. */
#ifndef AIRPLANE_H
#define AIRPLANE_H

#include <stdio.h>

typedef struct Airplane Airplane;

/* Returns NULL for bad dimensions or when allocation fails. The caller owns the result. */
Airplane *createAirplane(int rows, int seats, int isle1, int isle2);

void printAirplane(Airplane *airplane);

/* Same output as printAirplane, written to any stream. */
void writeAirplane(const Airplane *airplane, FILE *out);

/* Releases the airplane. NULL is allowed. The pointer is invalid afterwards. */
void freeAirplane(Airplane *airplane);

/* Returns 0 on success and -1 on failure. It does not change seat. */
int reserveSeat(Airplane *airplane, char seat[], int canMove);

#endif
