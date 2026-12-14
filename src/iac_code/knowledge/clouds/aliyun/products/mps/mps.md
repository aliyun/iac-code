# 媒体处理 MPS 产品入口

阿里云媒体处理 MPS（ApsaraVideo Media Processing，原 MTS）用于把多媒体数据转换成适合全平台播放的格式，并支持智能审核、内容理解、智能编辑等能力（[MPS 产品指南](https://help.aliyun.com/zh/mps/)）。本页面向 ROS 原生模板中的 `ALIYUN::MPS::Pipeline` 与 `ALIYUN::MPS::TranscodeJob`；其他 MPS 能力和字段以官方资源目录与产品指南为准，不要把产品能力名直接推断成这两个资源的属性。

## 核心选型

- `ALIYUN::MPS::TranscodeJob`：向指定管道提交一次转码作业，把输入 OSS 对象转成一个或多个输出对象。必填 `Input`、`OutputBucket`、`Outputs`、`PipelineId`，可选 `OutputLocation`，官方输出属性为 `JobIds`；能否提交取决于真实管道 ID、可访问的输入 OSS 对象以及输入输出 OSS 与 MPS 服务同地域。字段级输入、输出、配置迁移与排查判断见[转码作业提交、配置迁移与排查](knowledge://clouds/aliyun/products/mps/transcode-job.md)（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- `ALIYUN::MPS::Pipeline`：创建 MPS 管道（队列），作为作业排队与调度载体；官方必填属性仅 `Name`，输出属性为 `PipelineId`。需要模板统一管理管道生命周期、调度状态、MNS 通知或 RAM 授权时才声明它；名称、速度、状态、参数声明与必填表达、标识与引用、容量与配额处理见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)，已管理管道的后续更新见[管道增量更新与配置保留](knowledge://clouds/aliyun/products/mps/pipeline-update.md)（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- 管道生命周期二选一：同栈新建时声明 `ALIYUN::MPS::Pipeline`，作业 `PipelineId` 用 `{"Fn::GetAtt": ["<管道资源逻辑 ID>", "PipelineId"]}` 引用，形成先建管道、后提交作业的依赖；复用已有管道时不声明管道资源，`PipelineId` 由调用方提供的 String 参数承载真实管道 ID。
- 管道标识分三层：调用方指定的资源逻辑 ID（调用方用业务名指代管道时，该名称就是逻辑 ID，类型短名 `Pipeline` 不是逻辑 ID）、名称属性 `Name`、返回值 `PipelineId`。输出与作业引用必须指向模板中实际声明的那个逻辑 ID；不要把逻辑 ID、管道名称或 Bucket 名称当作管道 ID，逐项核对见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)。

## 关键约束

- 普通转码优先使用 `Standard` 管道；倍速、窄带高清与 AI/音频专项处理再评估对应管道类型。`Speed` 表示管道类型，`SpeedLevel` 是 1~3 的整数级别，二者不能互相替代。
- 转码作业全部属性不可原地更新，修改已管理作业的任何配置（如输出对象或所属管道）都意味着新建作业或替换资源：以原模板为基线只改本次明确请求的字段，其余作业属性及未涉及的资源、参数、输出逐项保持原样；可改范围、保留规则、三份清单与更改集核对步骤见[转码作业提交、配置迁移与排查](knowledge://clouds/aliyun/products/mps/transcode-job.md)。
- 对已纳入模板统一管理的管道做增量更新时执行最小差异：仅 `Name`、`State`、`Role` 及 `NotifyConfig` 的 `Topic`/`QueueName` 可随更新变更，且不更换管道 ID；`Speed`、`SpeedLevel` 不可更新、必须原值保留，改动会触发替换并使下游转码作业与输出引用的 `PipelineId` 失效。未被请求的资源、参数、输出一律原样保留，不擅自重命名既有逻辑 ID、参数名或输出名；调用方本次明确指定的标识与绑定属于请求内容，需落实并同步下游引用。可改范围、保留规则、替换影响与逐项核对清单见[管道增量更新与配置保留](knowledge://clouds/aliyun/products/mps/pipeline-update.md)。
- 输入与输出 OSS 均必须与 MPS 服务同地域：`OutputBucket` 只写 Bucket 名，输出地域由 `OutputLocation` 表达，输入地域由 `Input.Location` 表达，不要从 Bucket 名称推断地域（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- 作业是异步过程：模板输出 `JobIds` 只表示可获取提交的作业 ID，不等于转码完成或输出对象已生成；需要完成状态时查询作业或消费 MNS 通知。
- 遇到 `The resource "Pipeline" quota has been used up` 表示管道配额耗尽，应按配额流程处理，不要误判为输入输出字段错误；容量与配额判断见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)。
- 资料查询顺序：模板属性、必填、“允许更新”与返回值直接核对两个资源的官方定义，不必先查 OpenAPI 文档。MPS 的 OpenAPI 产品代号为 `Mts`、版本 `2014-06-18`；API 文档或调试工具按产品名 `MPS` 检索报“无可用 API 版本”时，显式指定该版本再查，不要按产品名反复重试。ROS 类型短名不是 OpenAPI 操作名：提交转码作业对应 `SubmitJobs`，按作业 ID 批量查询对应 `QueryJobList`（[MPS API 概览](https://help.aliyun.com/zh/mps/developer-reference/api-mts-2014-06-18-overview)）。文档抓取、检索或 API 元数据查询报域名解析失败、`temporarily unavailable` 等临时错误时，稍候按原调用重试一次；仍失败则改用本页及专题链接的官方资源定义与已收录知识继续判断，并如实报告临时失败，不要据此认定 API 或文档不受支持。

## 官方资料

- [MPS 产品指南](https://help.aliyun.com/zh/mps/)
- [MPS OpenAPI 概览（Mts/2014-06-18）](https://help.aliyun.com/zh/mps/developer-reference/api-mts-2014-06-18-overview)
- [`ALIYUN::MPS::Pipeline` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)
- [`ALIYUN::MPS::TranscodeJob` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)
