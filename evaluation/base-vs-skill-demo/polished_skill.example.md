Abstract
Deep learning has been widely applied to medical image segmentation, and many studies suggest that attention modules improve the performance of the network [12]. In this study, we propose a lightweight attention module (LAM) for ultrasound images, and the module was evaluated on a dataset of 312 cases. The results demonstrate that the proposed method achieves a Dice score of 0.87, which is higher than the baseline of 0.83 (Table 1). The improvement is associated with the reduction of false positives, and Fig. 2 shows representative examples. In summary, the LAM may offer a practical trade-off between accuracy and latency; further studies are needed on other modalities.

Introduction
Ultrasound segmentation remains difficult because of speckle noise and low contrast. The lightweight attention module (LAM) was designed to address this problem, and its architecture is described in Section 2. The variable $\alpha$ controls the fusion weight as in Eq. (1).

[12] A. Author et al. 2020. Attention for segmentation. IEEE TMI.

