# Pre-registration: ARX-style hash round is copy-class (lane criterion test, 2026-10-21)
Round on 16-bit lanes: x = x + k; x = rotl16(x, 7) ^ y; y = y + x; (add, rotate, xor, add: all lane operations).
Prediction (criterion): copy class (<1.3x copy) on AVX-512. Exactness: lane kernel equals scalar reference on
all 65,536 inputs. Must-fail: a one-bit-different constant must mismatch. Fixed before running.
