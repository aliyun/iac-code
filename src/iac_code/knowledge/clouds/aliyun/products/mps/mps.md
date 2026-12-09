# 媒体处理 MPS 产品入口

阿里云媒体处理 MPS（ApsaraVideo Media Processing，原 MTS）用于把多媒体数据转码成适合全平台播放的格式，并可对内容、文字、语音、场景做多模态分析，支持智能审核、内容理解与智能编辑（[官方产品说明](https://help.aliyun.com/zh/mps/)）。本页面向 ROS 原生模板中的 `ALIYUN::MPS::Pipeline` 与 `ALIYUN::MPS::TranscodeJob`，整理选型、依赖和操作判断；完整 API、控制台能力与其他资源类型以官方资源目录和产品指南为准。

## 核心选型

- 只需要提交一次转码作业并写入指定 OSS Bucket：使用 `ALIYUN::MPS::TranscodeJob`。必填 `Input`、`OutputBucket`、`Outputs`、`PipelineId`，可选 `OutputLocation`，官方输出为 `JobIds`。
- 需要为作业提供排队与调度载体：评估 `ALIYUN::MPS::Pipeline`。同栈新建适合管道生命周期由模板管理、需要配置通知或授权、或作业必须依赖本栈新建管道；复用已有管道适合管道由外部系统维护、模板只提交作业。
- 普通转码使用标准管道；倍速、窄带高清与 AI/音频管道用于专项处理。不要把 `Speed` 与 `SpeedLevel` 混用。
- 需要智能审核、内容理解、智能编辑等产品能力时，先查产品指南与官方 ROS 资源目录；不要把产品能力名直接推断成这两个资源的属性。

## 关键约束

- `ALIYUN::MPS::Pipeline` 官方必填属性仅 `Name`；可选 `Role`、`Speed`、`SpeedLevel`、`State`、`NotifyConfig`。`Name` 可含字母、数字及连字符等特殊字符，最长 128 bytes，且不能以特殊字符开头。`State` 取 `Active`（管道开启）或 `Paused`（管道暂停）；`Speed` 官方取值包括 `Boost`、`Standard`（默认）、`NarrowBandHDV2`、`AIVideoCover`、`AIVideoFPShot`、`AIVideoCensor`、`AIVideoMCU`、`AIVideoSummary`、`AIVideoPorn`、`AIAudioKWS`、`AIAudioASR`。`NotifyConfig` 可配置 `Topic` 或 `QueueName`（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- Pipeline 更新边界：`Name`、`Role`、`State`、`NotifyConfig` 可更新，`Speed`、`SpeedLevel` 不可更新。需要改变管道类型或级别时，按新建或替换评估，不要假设可原地修改。
- `ALIYUN::MPS::TranscodeJob` 必填 `Input`、`OutputBucket`、`Outputs`、`PipelineId`，可选 `OutputLocation`，输出 `JobIds`；全部属性均不可更新，作业输入、输出或管道变化时按新建或替换处理（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- 引用规则：同栈新建管道时，作业 `PipelineId` 用 `Fn::GetAtt` 取 Pipeline 的 `PipelineId`；复用已有管道时由调用方提供真实管道 ID。不要把资源逻辑 ID 或管道名称当作管道 ID。
- `Input` 是 map，`Outputs` 是 list；不要把 `Outputs` 写成单个对象，也不要把 `Input` 写成字符串。`Properties.Outputs` 与模板顶层 `Outputs` 名称相同但层级和含义不同。
- 输出 Bucket 必须与 MPS 服务同地域；`OutputBucket` 只填 bucket 名称，地域由 `OutputLocation` 表达。输入 OSS 的地域关系也需在提交前核对，不要用 bucket 名称推断地域。
- `SpeedLevel` 是整数管道级别，官方摘录给出 1~3；它与 `Speed` 表达不同维度，不能互相替代。

## 管道操作判断

- 复用已有管道：不声明 Pipeline，`PipelineId` 可由 String 参数承载真实管道 ID，减少重复资源和创建顺序依赖；仅为解决输入输出配置问题时，不要新建占位管道。
- 同栈新建：先声明 Pipeline，再让 TranscodeJob 引用其 `PipelineId`，形成先建管道、后提交作业的依赖；适合需要模板统一管理生命周期、通知或授权的场景。
- 调度与通知：`State` 为 `Active` 时管道开启，`Paused` 时暂停；需要异步结果可在 `NotifyConfig` 绑定 MNS `Topic` 或 `QueueName`，并确认 MNS 资源与权限已准备。需要主动确认时提交作业后查询结果。
- 授权：`Role` 表示当前 RAM 用户关联的角色；采用前确认角色与授权关系。完整格式以官方 schema 和 RAM 控制台为准。
- 容量与配额：管道不保证并发能力，默认并发为 200 且受资源情况影响；遇到 `"The resource \"Pipeline\" quota has been used up"` 时表示管道配额已用完，可提交工单申请配额（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)、[管道管理](https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk)）。
- 可选属性只在业务明确要求时填写；未要求时不要默认补齐 `State`、`Speed`、`SpeedLevel`、`NotifyConfig`、`OutputLocation`。

## 转码作业操作判断

- 输入配置：`Input` 至少包含 `Bucket`、`Location`、`Object`；`Object` 是包含文件名在内的完整 OSS 路径，并须按 UTF-8 做 URL Encoding。源文件为 ADPCM 或 PCM 时，`Audio` 与 `Container` 必填；OSS 设置防盗链白名单时需填 `Referer`，未设置则无需填写（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- 输出配置：`Outputs` 最多 30 项，每项至少包含 `OutputObject`（含文件名和扩展名的完整路径）与 `TemplateId`；多路输出逐项核对子字段，不要把单个输出对象当作列表。
- 模板与命名：优先使用可用系统预置模板，不满足需求再自定义，避免引用不可用模板。输出路径与输入路径相同时，文件不同名不会覆盖源文件；同名是否覆盖由 OSS 配置决定，禁止覆盖会导致写入失败。建议输出文件不与源文件同名，必要时使用 `{ObjectPrefix}`、`{FileName}` 等官方占位符（[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)）。
- 依赖与排查：输入对象、输出 Bucket、管道与地域关系会直接影响作业能否提交或执行；发现不匹配时调整资源或地域参数，不要拼接 URL，也不要把 bucket 名称当作管道 ID。

## 官方来源

- MPS 产品说明：https://help.aliyun.com/zh/mps/
- `ALIYUN::MPS::Pipeline`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278
- `ALIYUN::MPS::TranscodeJob`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob
- MPS 参数详情：https://help.aliyun.com/zh/mps/developer-reference/parameter-details
- SubmitJobs：https://help.aliyun.com/zh/mps/developer-reference/api-mts-2014-06-18-submitjobs
- 普通转码操作：https://help.aliyun.com/zh/mps/media-transcoding
- 管道管理：https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk
