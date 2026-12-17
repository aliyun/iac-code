# 规划语音能力与 NLS 项目

产品入口：[智能语音交互 NLS](knowledge://clouds/aliyun/products/nls/nls.md)。

## 何时采用

- 需要把音频转成文本、把文本转成语音，或分析声音事件、说话人特征与语种时，先按业务输入形态选择能力组合，而不是直接创建项目。完整服务对比见[智能语音交互功能特性](https://help.aliyun.com/zh/isi/getting-started/features/)。
- 语音识别需区分短语音、持续输入的实时音频流、已有录音或视频文件、直接上传文件；除能力外还要核对音频时长、采样率、格式、并发和结果时效。
- 语音合成需区分短文本、长文本、流式文本和设备端离线方案。离线语音合成依赖设备本地模型和 SDK 激活，适合无网络环境的播报、有声阅读和无障碍播报。
- 语音分析面向声音事件检测、说话人特征和语种分析；先确认分析对象与输出要求，再决定是否与识别或合成放在同一项目。

## 依赖与规划

- 项目是调用隔离和配置管理的基本单元。每个项目有 `AppKey`，调用通过 `AppKey` 使用项目绑定的服务配置或模型；项目数量目前没有限制，一个 `AppKey` 只对应一个基础模型。见[创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)与[产品常见问题](https://help.aliyun.com/zh/isi/support/common-faq-about-services/)。
- 语音识别模型不支持通过 API 参数动态切换。需要调用不同基础模型时，创建多个项目、分别配置模型并使用对应 `AppKey`，不要让一个项目在请求间切换模型。
- `ProjectType` 只用于简化控制台配置展示，不限制 API 调用能力。例如选择“仅语音识别”的项目，其 `AppKey` 仍可调用语音合成 API；不要把 `ProjectType` 当作服务权限或功能开关。
- 复用与新建的判断依据是生命周期和引用关系：应用只需要既有项目时，由调用方提供既有 `AppKey` 或 `ProjectId`，项目在栈外管理；项目需要由 ROS 创建、变更或输出给下游时，再声明 `ALIYUN::NLS::Project`，详见[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)。
- 项目删除不可恢复。删除前确认调用方、模型配置、计费归属和下游依赖，不要把删除当作普通重置。

## 容易踩的坑

- 只按“识别、合成、分析”三个词选型，未确认输入形态、时长、采样率、格式和结果时效，导致服务组合或项目数量不符合业务。
- 误以为一个 `AppKey` 可绑定多个基础模型，或用请求参数切换模型；应按模型拆分项目。
- 把 `ProjectType` 当作 API 权限，导致漏开实际需要的服务或错误限制调用方。
- 复用既有项目时为“补齐资源”再声明项目资源，实际创建出新的项目并改变调用归属。
- 直接删除项目前未确认调用方与配置；已删除项目无法恢复。

## 官方资料

- [智能语音交互功能特性](https://help.aliyun.com/zh/isi/getting-started/features/)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
- [智能语音交互产品常见问题](https://help.aliyun.com/zh/isi/support/common-faq-about-services/)
