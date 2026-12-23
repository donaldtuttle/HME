# Related work

HME belongs in comparisons of associative memory designs. The following primary literature supplies established operations and evaluation questions; it does not establish equivalence or performance for this implementation.

- **Tony A. Plate (1995), “Holographic Reduced Representations.”** IEEE Transactions on Neural Networks 6(3), 623–641. [Paper](https://www2.fiit.stuba.sk/~kvasnicka/CognitiveScience/6.prednaska/plate.ieee95.pdf), [DOI](https://doi.org/10.1109/72.377968). Describes distributed vector representations with circular-convolution association and approximate retrieval.
- **Kenny Schlegel, Peer Neubert, Peter Protzel (2021), “A comparison of Vector Symbolic Architectures.”** Artificial Intelligence Review. [Accepted manuscript](https://arxiv.org/abs/2001.11797), [DOI](https://doi.org/10.1007/s10462-021-10110-3). Compares eleven VSA designs, bundle capacity, unbinding, and combinations of binding and superposition.

HME shares distributed numeric patterns, superposition, and similarity scoring with this broader literature. Its actual encoding is a normalized 2D FFT outer-product pattern placed in a spatial patch. Its identity ranker also reads retained item vectors and patterns. These differences matter: a standard HRR implementation cannot be claimed merely because both systems use complex numbers or FFTs.

An explicit HRR or frequency-domain VSA implementation is a useful future baseline. Claims of architectural novelty or better recall require comparative measurements under matched information and storage budgets.

## Protected-neighbor similarity sweep

### What informed the edits

**Direct inspiration.** *Delta3R* prompted the question of how HME should correct an existing association. Yang Liu, Zhenwei Wang, and colleagues developed Frame-wise Delta Attention for streaming 3D reconstruction. Their method updates recurrent memory jointly with tokens from an incoming frame. HME’s experiment instead revised a single synthetic key–value pair through three successive writes. [Delta3R paper][delta3r]

**Baseline and representation.** The three-write baseline uses the Widrow–Hoff delta rule. Each write reads the target, subtracts its prediction from the revised value, then applies a correction at gain 0.35. The dense key–value matrix used to check HME belongs to the linear associative-memory tradition exemplified by Kohonen. [Widrow and Hoff][delta-rule] · [Kohonen][matrix-memory]

**Protection rule and precedent.** The experimental writer receives the clean target key and the clean key of one neighbor. It projects the target direction perpendicular to the neighbor and rescales it so the target receives the full correction. This guarantees zero direct change at the neighbor’s exact key. Fang, Jiang, and colleagues used null-space projection to preserve selected knowledge during language-model edits in *AlphaEdit*. We identified their paper as related work during the attribution review. Noisy recall and interference with other words still require measurement. [AlphaEdit paper][alphaedit]

### What HME measured

Across 4,096 paired synthetic memory banks and 35 cosine similarities from 0.65 to 0.99, the sweep changed 32 bits of one 64-bit word. Each bank contained that target, one designated neighbor, and ten other words. Both writers received the same starting memories and edits. Exact recall required all 64 bits to match on a noisy query.

| Target–neighbor cosine | Protected neighbor recall | Other ten words, three-write baseline | Other ten words, protected edit | Recall cost |
|---|---:|---:|---:|---:|
| 0.65 | 100.00% | 99.996% | 99.904% | 0.092 points |
| 0.82 | 100.00% | 99.99% | 98.64% | 1.35 points |
| 0.99 | 95.36% | 88.17% | 37.27% | 50.90 points |

The observed cost first exceeded one percentage point at 0.81. At 0.82 the simultaneous lower confidence bound first cleared that prespecified threshold (1.21 points). The threshold describes this noise level, word length, and immediate-recall task. The full sweep used dense updates. Both FFT-field writers were audited on 32 banks per similarity, and every audited bit decision matched the dense result. The contribution is the measured cost of protecting one known neighbor under these conditions. The agreement with the dense control gives no evidence of an advantage specific to the FFT representation.

The ordinary editor also recovered every clean probe of the other ten words across the grid. Under protection, clean recall on those words fell to 99.89% at cosine 0.82 and 55.84% at 0.99. Two companion studies varied the number of target bits changed (08) and the accuracy of the neighbor key supplied to the writer (09). Each used a fresh cohort with its own ordinary and exact-key controls. [Final paper, companion reports, protocols, and replay bundles](../experiments/protected_neighbor_v1/README.md)

### Primary sources

- Yang Liu, Zhenwei Wang (equal contributors), Yijia Guo, Pengfei Wang, Chenjie Cao, Junta Wu, Penghao Zhao, Jinhao Zhang, Junran Peng, Tengfei Wang, Chunchao Guo, and Zhaoxiang Zhang (2026). [Delta3R: Delta Memory for Streaming 3D Reconstruction][delta3r].
- Bernard Widrow and Marcian E. Hoff, Jr. (1960). [Adaptive Switching Circuits][delta-rule].
- Teuvo Kohonen (1972). [Correlation Matrix Memories][matrix-memory].
- Junfeng Fang, Houcheng Jiang, Kun Wang, Yunshan Ma, Jie Shi, Xiang Wang, Xiangnan He, and Tat-Seng Chua (2025). [AlphaEdit: Null-Space Constrained Knowledge Editing for Language Models][alphaedit].

[delta3r]: https://arxiv.org/abs/2612.31363
[delta-rule]: https://ntrl.ntis.gov/NTRL/dashboard/searchResults/titleDetail/AD241531.xhtml
[matrix-memory]: https://papers.baulab.info/papers/Kohonen-1972.pdf
[alphaedit]: https://proceedings.iclr.cc/paper_files/paper/2025/hash/29c8c615b3187ee995029284702d3f43-Abstract-Conference.html
