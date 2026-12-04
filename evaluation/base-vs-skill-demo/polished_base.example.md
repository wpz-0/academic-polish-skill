Abstract
Deep learning has been widely applied to medical image segmentation, and many studies demonstrate that attention modules substantially improve network performance [13]. In this study, a lightweight attention module (LAM) is proposed for ultrasound images and evaluated on a dataset of 320 cases. The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1). The improvement is caused by the reduction of false positives, as shown in Fig. 2. In summary, the LAM offers a practical trade-off between accuracy and latency; further studies on other modalities are warranted.

Introduction
Ultrasound segmentation remains difficult because of speckle noise and low contrast. The lightweight attention module (LAM) was designed to address this problem, and we describe its architecture in Section 2. The variable $\alpha$ controls the fusion weight as in Eq. (1).

[12] A. Author et al. 2020. Attention for segmentation. IEEE TMI.

