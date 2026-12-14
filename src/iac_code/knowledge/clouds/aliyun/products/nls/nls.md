# 智能语音交互 NLS

## 产品用途

阿里云智能语音交互（NLS/ISI）提供语音识别、语音合成、语音分析和设备端离线语音合成能力，适用于语音搜索、控制口令、实时转写、录音或视频转写、短文本播报、文章朗读、声音事件检测、说话人特征与语种分析等场景。先确认音频输入形态、时长、结果时效和是否需要离线能力，再规划项目；能力对比见[智能语音交互功能特性](https://help.aliyun.com/zh/isi/getting-started/features/)。

在 ROS 中，`ALIYUN::NLS::Project` 用于创建智能语音交互项目：项目通过 `AppKey` 承载服务配置与模型绑定，调用方以 `AppKey` 标识项目，`ProjectId` 是项目 ID。

## 核心选型

以下判断各自链接同目录专题，细节按需读取：

- 先确定能力组合，再决定项目数量与模型绑定：识别区分实时音频流与录音/视频文件转写，合成区分短文本、长文本、流式文本与设备端离线，分析关注声音事件、说话人特征或语种，详见[规划语音能力与 NLS 项目](knowledge://clouds/aliyun/products/nls/plan-speech-capabilities-and-projects.md)。
- 项目生命周期需要由 ROS 栈管理，或栈内资源与 Outputs 需要引用项目标识时，声明 `ALIYUN::NLS::Project`；该类型只创建项目，不能导入既有项目。仅复用栈外已有项目时由调用方传入既有标识，不要重复创建，详见[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)。
- 仅当既有项目已承载线上调用，且要改 `Name`/`ProjectType`/`SdkType`/`Description` 或改由新模板、新栈交付时才涉及迁移：四项均不可原地更新，新建项目承载目标配置；调用方显式切换新 `AppKey` 并用真实请求验证（旧 `AppKey` 不自动指向新配置）；切换期保留旧项目作回退，确认无流量后再单独处置旧项目；触碰旧栈前先用更改集等预览实际更新行为。逐步核对与保护规则见[项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/nls/migrate-project-configuration.md)。未上线草稿、纯模板结构调整或无线上调用需要保护时不属于迁移，按创建流程处理，不必读取迁移专题。
- 调用方显式指定的资源逻辑 ID、参数名与取值绑定逐字沿用；仅未指定的输入按约定命名，不重复生成参数，也不附加未被要求的字段。参数与输出的逐项核对见[项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)。
- `ProjectType` 是控制台能力配置入口，官方定义当前列出的取值为 `SpeechRecognitionOnly`、`SpeechSynthesisOnly`、`SpeechRecognitionAndSynthesisAndAnalysis`、`DeviceSDKSolution`；`SdkType` 只用于设备端或离线 SDK 场景，两组取值不能混用。各取值含义与 `SdkType` 取值见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。
- 同一套模板只在部分环境创建项目时，资源与引用其输出的 Outputs 必须使用相同 `Condition`，详见[按环境条件化创建 NLS 项目](knowledge://clouds/aliyun/products/nls/conditional-deployment.md)。
- 调用前需另行准备服务开通、AccessKey 权限和访问令牌；`AppKey` 不是令牌，凭据不写入模板、参数默认值或 Outputs，详见[调用 NLS 服务与管理访问令牌](knowledge://clouds/aliyun/products/nls/call-nls-and-manage-token.md)。

## 关键约束

- 四个属性都是 `Properties` 下的一级字符串：按当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)，`Name` 与 `ProjectType` 必填，`Description` 与 `SdkType` 可选；取值逐字、区分大小写匹配，业务明确指定的类型或 SDK 显式写入，未要求的可选属性不主动补齐。
- 官方确认的 `Fn::GetAtt` 输出只有 `AppKey` 与 `ProjectId`，用本栈项目资源逻辑 ID 引用；输入属性不能当返回值，资源 `Ref` 的返回语义未列出。
- 官方定义未列出必填前置或配套资源，不要为项目附加网络、计算等依赖；ROS 模板只创建项目并输出必要标识，运行时配置与凭据由应用侧或密钥管理体系管理。

## 操作判断

- 本页关键约束已对照当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)核实，可直接据此作答，不必再打开专题复核同一结论；专题只按需读取入口未覆盖的细节，足以作答即停止，不沿其内部链接逐页展开相邻专题，也不重复抓取同一页面。
- 链接只记录出处；网络或字段查询工具临时不可用时按已核实结论继续，不把临时失败当作属性或 API 不受支持。仅当需要未覆盖字段、其他 NLS 资源类型或怀疑定义已更新时才查 ROS 资源目录、资源定义或 `GetResourceType`；标注冲突先核对定义页原文，仍无法确认的字段保留未知，不用默认值、类比或其他产品规则填充。
- 参数必填、取值限制、`NoEcho` 等字段语义以[ROS 模板结构说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)为准，条件函数等 ROS 通用写法以[ROS 官方文档](https://help.aliyun.com/zh/ros/)为准；服务开通、鉴权与运行时排障以智能语音交互产品文档为准，API/SDK 文档不能反推 ROS 属性层级或校验规则。
