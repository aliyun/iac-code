# 智能语音交互 NLS

## 产品用途

阿里云智能语音交互（NLS/ISI）提供语音识别、语音合成、语音分析和设备端离线语音合成能力，适用于语音搜索、控制口令、实时转写、录音或视频转写、短文本播报、文章朗读、声音事件检测、说话人特征与语种分析等场景。选型时应先确认音频输入形态、时长、结果时效和是否需要离线能力，再规划项目；能力对比见[智能语音交互功能特性](https://help.aliyun.com/zh/isi/getting-started/features/)。

在 ROS 中，`ALIYUN::NLS::Project` 用于创建智能语音交互项目。项目通过 `AppKey` 标识并承载服务配置与模型绑定，`ProjectId` 是项目 ID。本页覆盖产品选型、ROS 模板设计与配置判断，不覆盖账号权限、部署执行、库存、配额或运行时健康。

按需读取专题：

- [规划语音能力与 NLS 项目](knowledge://clouds/aliyun/products/nls/plan-speech-capabilities-and-projects.md)
- [选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)
- [创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)
- [项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/nls/migrate-project-configuration.md)
- [项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)
- [按环境条件化创建 NLS 项目](knowledge://clouds/aliyun/products/nls/conditional-deployment.md)
- [调用 NLS 服务与管理访问令牌](knowledge://clouds/aliyun/products/nls/call-nls-and-manage-token.md)

## 核心选型

- 语音识别要区分实时音频流、录音或视频文件转写；语音合成要区分短文本、长文本、流式文本和设备端离线方案；语音分析关注声音事件、说话人特征或语种。先确定能力组合，再决定项目数量与模型绑定，详见[规划语音能力与 NLS 项目](knowledge://clouds/aliyun/products/nls/plan-speech-capabilities-and-projects.md)。
- 项目生命周期需要由 ROS 栈管理，或下游资源与 Outputs 需要引用本项目标识时，声明 `ALIYUN::NLS::Project`。应用仅复用栈外已有项目时，不要重复创建项目，改由调用方传入既有标识，详见[创建 NLS 项目并引用项目标识](knowledge://clouds/aliyun/products/nls/create-and-reference-project.md)。
- 既有项目已承载线上调用而需要变更名称、类型、SDK 或描述，或要把项目配置改由新模板、新栈交付时，不要假定原地修改生效：按“新建项目承载目标配置 → 调用方显式切换新 `AppKey` 并验证 → 确认旧项目无调用与依赖后再单独处置”的顺序迁移；旧 `AppKey` 不会自动指向新配置，迁移期间保护既有项目不被模板变更或清理误动，详见[项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/nls/migrate-project-configuration.md)。
- 调用方显式指定的资源逻辑 ID、参数名与取值绑定优先，逐字沿用；仅未指定的输入按约定命名，不重复生成默认参数，也不附加未被要求的参数字段。输出只经 `Fn::GetAtt` 引用官方确认的 `AppKey`、`ProjectId`。输入条件判断与参数、引用的逐项核对见[项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)。
- `ProjectType` 是项目能力入口的配置项，`SdkType` 只用于设备端或离线 SDK 场景；两者不是同一组取值，详见[选择 NLS 项目类型与 SDK 类型](knowledge://clouds/aliyun/products/nls/select-project-type-and-sdk.md)。
- 同一套模板只在部分环境创建项目时，资源与引用其输出的 Outputs 必须使用相同 `Condition`，详见[按环境条件化创建 NLS 项目](knowledge://clouds/aliyun/products/nls/conditional-deployment.md)。
- 应用调用前需另行准备服务开通、AccessKey 权限和访问令牌；`AppKey` 不是令牌，凭据不写入模板，详见[调用 NLS 服务与管理访问令牌](knowledge://clouds/aliyun/products/nls/call-nls-and-manage-token.md)。

## 关键约束

- 当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)要求 `Name` 与 `ProjectType`，`Description` 与 `SdkType` 可选；四个属性均标为不允许更新，变更配置的迁移顺序与既有项目保护见[项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/nls/migrate-project-configuration.md)。属性都是 `Properties` 下的一级字符串，不要照搬 API/SDK 参数层级或虚构嵌套对象。
- `ProjectType` 与 `SdkType` 的取值必须逐字、区分大小写地匹配官方定义，两组取值不能混用；业务明确指定的类型或 SDK 要显式写入，未要求的可选属性不要主动补齐。
- 官方确认的 `Fn::GetAtt` 输出只有 `AppKey` 与 `ProjectId`，用本栈项目资源逻辑 ID 引用；资源 `Ref` 的返回语义未列出，输入属性不能当返回值，逐项判断见[项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)。
- 官方定义未列出必填前置资源或配套资源；不要为项目附加网络、计算等依赖。其他 NLS 资源类型、字段长度、字符限制或联动条件未确认时，查询 ROS 资源目录或 `GetResourceType`，不要推断。
- ROS 模板只创建项目并输出必要标识。AccessKey、AccessKey Secret、访问令牌和模型配置由应用侧或密钥管理体系管理，不写入模板、参数默认值或 Outputs。

## 操作判断

- 本页与专题列出的必填项（`Name`、`ProjectType`）、四个 String 属性、不允许更新边界、`ProjectType`/`SdkType` 枚举和 `Fn::GetAtt` 输出（`AppKey`、`ProjectId`）已对照当前[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)核实，可直接使用；链接只记录出处，不要求联网再抓取同一页面复核。网络不可用时按这些已核实结论执行，不要反复重试抓取。
- 仅当需要本页未覆盖的字段、其他 NLS 资源类型或怀疑定义已更新时，才查询当前 ROS 资源定义或 `GetResourceType`；服务开通、鉴权和运行时排障以智能语音交互产品文档为准。API/SDK 文档不能反推 ROS 属性层级或校验规则。
- 查询入口之间标注冲突时，先核对当前官方资源定义；仍无法确认的关键字段保留未知，不用默认值、类比或其他产品规则填充。
- 参数必填、取值限制、`NoEcho` 等字段语义以[ROS 模板结构说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)为准；本项目参数声明、默认命名与输出引用的逐项判断见[项目输入条件与输出引用](knowledge://clouds/aliyun/products/nls/project-inputs-and-output-references.md)。
- 条件函数等其余 ROS 通用写法以[ROS 官方文档](https://help.aliyun.com/zh/ros/)为准；本页只覆盖 NLS 相关的选择与约束。

## 官方资料

- [ALIYUN::NLS::Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [智能语音交互功能特性](https://help.aliyun.com/zh/isi/getting-started/features/)
- [创建和管理智能语音交互项目](https://help.aliyun.com/zh/isi/user-guide/manage-projects/)
- [智能语音交互产品常见问题](https://help.aliyun.com/zh/isi/support/common-faq-about-services/)
- [获取访问令牌](https://help.aliyun.com/zh/isi/user-guide/obtain-an-access-token-1/)
- [智能语音交互快速入门](https://help.aliyun.com/zh/isi/getting-started/start-here/)
