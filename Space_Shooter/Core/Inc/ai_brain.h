#ifndef AI_BRAIN_H
#define AI_BRAIN_H

#include <stdint.h>

// Takes a pointer to an array of normalized floats.
// Returns an integer representing the chosen action index.
uint8_t get_ai_action(float* nn_inputs);

#endif // AI_BRAIN_H
