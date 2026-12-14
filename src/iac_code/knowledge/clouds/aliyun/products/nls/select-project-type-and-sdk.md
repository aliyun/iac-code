# 选择 NLS 项目类型与 SDK 类型

产品入口：[智能语音交互 NLS](knowledge://clouds/aliyun/products/nls/nls.md)。

## 何时采用

- 创建 `ALIYUN::NLS::Project` 时，当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)要求 `Name` 与 `ProjectType`；`Description` 与 `SdkType` 可选。四个属性均标为“允许更新：否”，变更类型或 SDK 不应依赖栈内属性原地更新。
- `ProjectType` 决定控制台展示的功能配置入口，不限制 API 调用能力。选择时应优先反映控制台需要管理的配置，而不是把它当作服务权限。
- `SdkType` 只在设备端解决方案或离线语音合成 SDK 场景核对；普通识别、普通合成或分析项目不要主动补齐。

## 配置判断

- `ProjectType` 与 `SdkType` 都是 `Properties` 下的一级字符串属性，可写字面量，也可引用已声明的 String 参数。不要把 API/SDK 参数名、参数层级或嵌套结构照搬为 ROS 属性。
- 官方资源定义当前列出的 `ProjectType` 取值包括：
  - `SpeechRecognitionAndSynthesisAndAnalysis`：语音识别、语音合成与语音分析。
  - `SpeechRecognitionOnly`：仅语音识别。
  - `SpeechSynthesisOnly`：仅语音合成。
  - `DeviceSDKSolution`：设备端解决方案。
- 官方资源定义当前列出的 `SdkType` 取值包括：
  - `DeviceSideSolutionSDK`：面向设备端的解决方案 SDK。
  - `StandardTTSOfflineSDK`：标准版 SDK。
  - `ProTTSOfflineSDK`：专业版 SDK。
- 由调用方选择类型时，可将类型声明为 String 参数并用 `AllowedValues` 约束业务允许的官方取值。参数名、取值集合和顺序按业务要求确定，不要凭知识库示例自造或改写。显式绑定优先、未指定输入的默认命名与参数去重见[项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)。
- `Name` 与 `Description` 在资源定义中未给出长度或字符约束；需要精确校验时查询当前资源定义或控制台实际校验，不要自行补规则。
- 业务明确指定的类型、SDK 或能力组合要落实到对应属性，即使看起来等于服务默认值；未要求的 `Description`、`SdkType` 不要为“字段补全”而添加。

## 容易踩的坑

- 取值逐字匹配、区分大小写；不要翻译、改写或自造变体，也不要把 `ProjectType` 与 `SdkType` 两组取值混用。
- 把 `SdkType` 当成项目类型，或给非设备场景主动添加 SDK 类型。
- 期望修改 `ProjectType`、`SdkType`、`Name` 或 `Description` 原地生效；官方资源定义标为不允许更新，确需变更时先核对替换行为和下游引用，迁移顺序与旧项目保护见[项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/nls/migrate-project-configuration.md)。
- 因 `GetResourceType` 属性摘要、离线资料或截断摘录把 `ProjectType` 标为可选而省略该属性。官方资源定义页属性表将 `Name` 与 `ProjectType` 均标为必填（已对照定义页原文核实）；表格转写或截断摘录可能错位“必须”列，标注冲突时以定义页原文为准，不据摘要或摘录省略必填属性。
- 对未给出的长度、字符、联动条件自行推断并写成校验规则。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
