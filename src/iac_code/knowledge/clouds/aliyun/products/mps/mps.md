# 媒体处理 MPS 产品入口

阿里云媒体处理 MPS（ApsaraVideo Media Processing，原 MTS）用于把多媒体数据转码成适合全平台播放的格式，并可对内容、文字、语音、场景做多模态分析，支持智能审核、内容理解与智能编辑（[官方产品说明](https://help.aliyun.com/zh/mps/)）。本页面向 ROS 原生模板中的 `ALIYUN::MPS::Pipeline` 与 `ALIYUN::MPS::TranscodeJob`，整理选型、依赖和操作判断；完整 API、控制台能力与其他资源类型以官方资源目录和产品指南为准。查证顺序：先用本页结论，再读对应专题，未覆盖的属性细节查官方资源 schema；链接用于溯源，抓取失败（如离线无法解析域名）时不要反复重试或据搜索摘要推断约束，按已核对结论配置并标注待确认项。

## 核心选型

- 只需要提交一次转码作业并写入指定 OSS Bucket：使用 `ALIYUN::MPS::TranscodeJob`，必填属性与输出见下方「关键约束」。
- 需要为作业提供排队与调度载体：评估 `ALIYUN::MPS::Pipeline`。同栈新建适合管道生命周期由模板管理、需要配置通知或授权、或作业必须依赖本栈新建管道；复用已有管道适合管道由外部系统维护、模板只提交作业。
- 新建管道时按作业处理类型在创建前一次性选定 `Speed`（缺省即默认 `Standard`），`Speed`、`SpeedLevel` 创建后不可更新；取值对照与选错后的新建/替换评估见[创建管道时定型管道类型](knowledge://clouds/aliyun/products/mps/pipeline-type-selection.md)。
- 需要智能审核、内容理解、智能编辑等产品能力时，先查产品指南与官方 ROS 资源目录；不要把产品能力名直接推断成这两个资源的属性。

## 关键约束

- `ALIYUN::MPS::Pipeline` 是创建型资源，由栈新建并管理管道，不是只读查询入口。官方必填属性仅 `Name`；可选 `Role`、`Speed`、`SpeedLevel`、`State`、`NotifyConfig`；官方返回属性仅 `PipelineId`。`Name` 可含字母、数字及连字符等特殊字符，最长 128 bytes，且不能以特殊字符开头。`State` 取 `Active`（管道开启）或 `Paused`（管道暂停）；`NotifyConfig` 可配置 `Topic` 或 `QueueName`（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- `ALIYUN::MPS::TranscodeJob` 必填 `Input`、`OutputBucket`、`Outputs`、`PipelineId`，可选 `OutputLocation`，输出 `JobIds`；全部属性均不可更新，作业输入、输出或管道变化时按新建或替换处理（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- 引用规则：资源逻辑 ID 是 `Resources` 中声明的键名；调用方以「〈名称〉对应本资源」点名时，「对应」前的名称就是键名，即使看似动词、输出或交付用语也逐字采用，不要改用「对应」后的类型词。`Fn::GetAtt` 第一个元素逐字等于该键名，第二个元素只能是该类型官方返回属性名。同栈新建管道时，作业 `PipelineId` 与相关输出都用 `Fn::GetAtt` 读取官方返回属性，不要用输入参数、`Ref` 资源自身、逻辑 ID 字符串或管道名称替代；复用已有管道时由调用方提供真实管道 ID。资源按 `Condition` 启用时，读取其返回属性的输出须声明同一条件，否则条件为假时引用无法解析。逐项核对路径见[引用管道 ID 与条件生效](knowledge://clouds/aliyun/products/mps/pipeline-id-and-conditions.md)（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 参数接入：资源属性接调用方明确绑定的参数，同一属性不再另设重复参数。「必填参数」以不设置 `Default` 实现；`Required` 仅影响控制台前端显示、不参与参数验证，「必填」字样不构成对该字段的点名，未被点名时不写入（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。参数只保留 `Type` 与调用方按字段名明确指定的字段；绑定、命名与逐项排查见[引用管道 ID 与条件生效](knowledge://clouds/aliyun/products/mps/pipeline-id-and-conditions.md)。
- `Input` 是 map，`Outputs` 是 list；不要把 `Outputs` 写成单个对象，也不要把 `Input` 写成字符串。`Properties.Outputs` 与模板顶层 `Outputs` 名称相同但层级和含义不同。
- 输出 Bucket 必须与 MPS 服务同地域；`OutputBucket` 只填 bucket 名称，地域由 `OutputLocation` 表达。输入 OSS 的地域关系也需在提交前核对，不要用 bucket 名称推断地域。

## 管道操作判断

- 复用已有管道：不声明 Pipeline，`PipelineId` 可由 String 参数承载真实管道 ID，减少重复资源和创建顺序依赖；仅为解决输入输出配置问题时，不要新建占位管道。
- 同栈新建：创建前按上文类型选型专题确定 `Speed`（及需要时的 `SpeedLevel`），再声明 Pipeline 并让 TranscodeJob 引用其 `PipelineId`，形成先建管道、后提交作业的依赖；适合需要模板统一管理生命周期、通知或授权的场景。
- 调度与通知：`State` 为 `Active` 时管道开启，`Paused` 时暂停；需要异步结果可在 `NotifyConfig` 绑定 MNS `Topic` 或 `QueueName`，并确认 MNS 资源与权限已准备。需要主动确认时，作业提交对应 [SubmitJobs](https://help.aliyun.com/zh/mps/developer-reference/api-mts-2014-06-18-submitjobs) API，提交后查询作业结果。
- 授权：`Role` 表示当前 RAM 用户关联的角色；采用前确认角色与授权关系。完整格式以官方 schema 和 RAM 控制台为准。
- 容量与配额：管道不保证并发能力，默认并发为 200 且受资源情况影响；遇到 `"The resource \"Pipeline\" quota has been used up"` 时表示管道配额已用完，可提交工单申请配额（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)、[管道管理](https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk)）。
- 可选属性只在业务明确要求时填写；未要求时不要默认补齐 `State`、`NotifyConfig`、`OutputLocation` 等，`Speed` 未要求时省略即默认 `Standard` 标准管道，不要为「定型」额外显式补写。计划提交专项作业时，处理类型本身就是对 `Speed`（及需要时的 `SpeedLevel`）的明确业务要求，必须在创建时定型，不能因属性可选而省略（见类型选型专题）。调用方逐项交付的外部输入同样不属于「未要求」：可选只表示服务侧有默认值，交付项仍须逐项建参数接入。

## 转码作业操作判断

- 输入配置：`Input` 至少包含 `Bucket`、`Location`、`Object`；`Object` 是包含文件名在内的完整 OSS 路径，并须按 UTF-8 做 URL Encoding。源文件为 ADPCM 或 PCM 时，`Audio` 与 `Container` 必填；OSS 设置防盗链白名单时需填 `Referer`，未设置则无需填写（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- 输出配置：`Outputs` 最多 30 项，每项至少包含 `OutputObject`（含文件名和扩展名的完整路径）与 `TemplateId`；多路输出逐项核对子字段，不要把单个输出对象当作列表。
- 模板与命名：优先使用可用系统预置模板，不满足需求再自定义，避免引用不可用模板。输出路径与输入路径相同时，文件不同名不会覆盖源文件；同名是否覆盖由 OSS 配置决定，禁止覆盖会导致写入失败。建议输出文件不与源文件同名，必要时使用 `{ObjectPrefix}`、`{FileName}` 等官方占位符（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)）。
- 依赖与排查：输入对象、输出 Bucket、管道与地域关系会直接影响作业能否提交或执行；发现不匹配时调整资源或地域参数，不要拼接 URL，也不要把 bucket 名称当作管道 ID。
