# Matched feature counts and individual recall

Local plan frozen on 16 December 2026 before the new tuning search. Earlier trials are known. The local hashes detect subsequent changes and are not an external registration.

## Question

Does reducing the real control from 201 to 97 features remove the earlier capacity advantage over HME with 97 complex features? Use fresh random banks, lock one ridge multiplier per model and change no settings on the held-out banks. Compare five configurations within a 266,304-byte cap on retained numeric arrays per bank.

| Name | Key features and decoder | Bytes |
|---|---|---:|
| hme97 | 97 complex phase features, HME aligned field, complex ridge, 32 complex output pairs | 266,304 |
| real97 | 64 real linear coordinates plus the first 33 products, real ridge | 87,696 |
| real201 | 64 real linear coordinates plus 137 products, real ridge | 265,328 |
| phase194 | Concatenate real and imaginary parts of the same 97 phase features, unrestricted real ridge | 250,656 |
| real194 | 64 real linear coordinates plus 130 products, real ridge | 250,656 |

The primary contrast matches the number of feature entries. Complex entries and real entries differ in scalar representation and decoder constraints. The 194-column controls match real column count, output representation and retained bytes. The phase194 control has no FFT. It uses the same phase map while relaxing the coupling of paired outputs. Its sine and cosine components are dependent. No comparison presumes that the components are independent. A 201-complex-feature patch would exceed the cap. The design tests this pair of nested real feature maps, not all possible ways to add features.

## Inputs, scoring and inference

Use NumPy default_rng seeds 72530000 through 72530031 for tuning and 82530000 through 82530127 for independent evaluation. Each bank draws 256 standard Gaussian rows of length 64 and normalizes each to direction x. Next draw 256 by 64 uniform bits with integers(2, size=(256,64)), map them to independent signs via 2b−1. Last draw Gaussian noise with standard deviation 0.0125 per coordinate. Keys are 8x. Clean cues are 16x, noisy cues are 16 times the normalized perturbed direction. Every integer load from 32 to 256 uses the first n rows. Query each stored association once with each cue type. The methods share inputs, loads and cues. No marker, priority, candidate set, raw lookup, selective admission, local window or decay. Each incremental write sees only the current pair.

A correct word has all 64 output signs correct, with zero mapped to positive. Primary outcome is noisy exact recall averaged across banks. Capacity is the last load in the initial contiguous range with at least 90% correct, using unrounded counts. Use 31 for immediate failure and 256 for passing throughout. Also report clean capacity, 95% and 50% thresholds, any return to 90% after failure, per-bit accuracy and pooled shifted-label accuracy (roll +1 in each prefix, expected 47–53%). The independent unit is the bank.

Predefined paired capacity differences are real201 minus hme97 (original gap on fresh data), real97 minus hme97 (matched gap), real201 minus real97 (nested map extension), real194 minus phase194 (equal real width), phase194 minus hme97 (decoder and storage change), real194 minus real97 and real201 minus real194. When the original gap is positive, describe the fraction removed by narrowing as (real201 − real97) / (real201 − hme97). Report differences in memories even if the fraction is undefined. An interval spanning zero leaves the direction uncertain. A small gap does not prove equivalence. Use 10,000 paired bootstrap resamples of all 128 held-out banks with replacement using default_rng(91823021). Preserve pairing across loads, models and cues. Report nearest 2.5th and 97.5th percentiles for discrete counts, ordinary percentiles for rates and fractions. Intervals are descriptive and conditional on the chosen multipliers.

## Encodings

For a key or query let z be 8 times its unit direction. The phase map is exp(1.25 i h) coordinatewise, where h contains z followed by the first 33 coordinates of (z + roll(z,17))/sqrt(2). The product map concatenates z with z times copies of z rolled by 17, 29 and 1 respectively, truncated at the stated width. The three real product maps are nested. All real outputs are 64 signs. The complex value packs the first and last 32 signs as real and imaginary parts.

Evaluate HME using unmodified ConsolidatingMemory at 6bd9f3f8637cd147513417c28ae089ace5be329b. Consolidate before writing. Use one aligned 129 × 129 complex128 field, 48-byte control, no Hann window or decay and squared-norm gain. Recover G and C from the mass-compensated moment. Verify that there is no ledger. Real states retain the upper triangle of G, all 64 rows of C and one count, using 8[d(d+1)/2 + 64d + 1] bytes. Exclude transient computation, code, fixed hyperparameters, inputs and evaluation logs. All components are FP64. A raw list of 256 FP64 pairs also fits. This is a synthetic capacity experiment without attention or model weights.

## Selection and verification

Use the ridge readout C (G + lambda I)^(-1) phi(q), with G the feature Gram matrix, C the value-feature cross-product, lambda = rho trace(G)/d. Fit just one scalar rho per method. Search 10^(j/100) for j = −600, −575, …, 100. Refine by offsets ±5, ±10, ±15, ±20 from the best coarse j inside the same bounds. Maximize noisy capacity on the 32 tuning banks, then mean exact noisy recall over all 225 sizes, then prefer smaller j. Direct sufficient statistics and a spectral solve may accelerate tuning. Record the selected coefficients and hashes before evaluation. Apply the same selected value across sizes and cue types. Retain per-query exact decisions and validate against an independent sample-space formulation. The study changes no shipped method or historical benchmark.
