# MPS 管道创建、复用与调度

返回[媒体处理 MPS 产品入口](knowledge://clouds/aliyun/products/mps/mps.md)。本页面向 `ALIYUN::MPS::Pipeline` 的创建、复用、调度、通知授权、容量与配额处理；字段级定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)为准。

## 何时新建或复用

- 复用已有管道：管道已由外部系统维护，模板只需要提交 `ALIYUN::MPS::TranscodeJob`。此时不声明 Pipeline，`PipelineId` 由调用方提供真实 ID，通常经 `Ref` 引用 String 参数；复用可减少重复资源和创建顺序依赖。模板更新不会自动维护该管道的状态、通知或配额，变更前与管道所有方确认调度策略，避免多个模板同时修改同一管道。
- 同栈新建管道：管道生命周期、名称、状态、MNS 通知或 RAM 角色需要随 ROS 模板统一管理，且作业必须依赖本栈管道。先声明 Pipeline，再让 TranscodeJob 的 `PipelineId` 使用 `{"Fn::GetAtt": ["<PipelineLogicalId>", "PipelineId"]}`；该引用表达先建管道、后提交作业的依赖。
- 仅为了补齐输入输出或转码模板配置时，不要新建占位管道；这类问题属于作业配置，先按[转码作业提交与排查](knowledge://clouds/aliyun/products/mps/transcode-job.md)核对 `Input`、`Outputs` 或模板选择。

## 创建与配置决策

- `Name` 是创建管道的唯一必填属性，可包含字母、数字及连字符（`-`）等特殊字符，最长 128 bytes，且不能以特殊字符开头；按字节校验，不要按字符数估计（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- `State` 仅接受 `Active` 或 `Paused`：`Active` 表示管道开启、作业可被 MPS 调度执行；`Paused` 表示管道暂停。需要暂停调度时用状态更新，不要删除管道规避排障。
- `Speed` 是管道类型，官方取值为 `Boost`（倍速转码）、`Standard`（默认，标准管道）、`NarrowBandHDV2`（窄带高清 2.0）、`AIVideoCover`（智能截图）、`AIVideoFPShot`（视频 DNA）、`AIVideoCensor`（智能审核）、`AIVideoMCU`（智能标签）、`AIVideoSummary`（视频摘要）、`AIVideoPorn`（视频鉴黄）、`AIAudioKWS`（音频关键字识别）、`AIAudioASR`（语音转文字）。普通转码优先使用 `Standard`；专项任务按管道类型选择，官方说明任务类型与管道不匹配会执行失败（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)、[管道概述](https://help.aliyun.com/zh/mps/piping-overview)）。
- `SpeedLevel` 是整数管道级别，有效值 1~3。倍速管道业务侧的 5/10/20/30 倍速档位不是 `SpeedLevel` 取值，不要混写；未在官方定义中确认的 `Speed` 与 `SpeedLevel` 配套关系不要臆测（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)、[管道概述](https://help.aliyun.com/zh/mps/piping-overview)）。
- 需要异步结果时在 `NotifyConfig` 中配置轻量消息队列（原 MNS）`Topic` 或 `QueueName`：`QueueName` 在该管道上的作业执行结束后把执行结果发送到绑定队列；`Topic` 会以消息形式推送到多个队列或订阅地址。启用前确认 MNS 资源、订阅关系和权限已准备；需要主动确认结果时，提交作业后仍应查询作业状态（[参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)）。
- `Role` 表示当前 RAM 用户关联的角色。采用前确认角色存在且已具备 MPS 访问 OSS/MNS 所需授权；完整角色格式以 schema 与 RAM 控制台为准，不要凭记忆填写。
- `State`、`Speed`、`SpeedLevel`、`NotifyConfig`、`Role` 均为可选能力，只有业务明确要求或需要解决对应调度、通知、授权问题时才填写，避免默认补齐覆盖业务意图。

## 更新与替换边界

- `Name`、`Role`、`State`、`NotifyConfig` 可更新；`Speed`、`SpeedLevel` 不可更新。需要改变管道类型或级别时，按新建管道、迁移作业引用或替换资源评估，不要假设原地修改可行（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- 同栈新建管道时，作业对 `PipelineId` 的 `Fn::GetAtt` 引用会形成依赖；删除或替换管道必须同步处理作业引用，避免引用悬空。
- 复用外部管道时，不要通过 ROS 模板直接修改外部管道的名称、状态或通知，除非已与所有方确认变更影响。

## 容量、通知与配额

- 官方使用限制给出每个阿里云账号在每个服务地域默认可创建 1 个倍速转码管道、1 个默认智能生产管道、4 个其他管道；创建前确认目标类型仍在该配额内（[管道概述](https://help.aliyun.com/zh/mps/piping-overview)）。
- 不同类型管道的并发能力不同，同账号同地域同类型管道共享该类型并发，任务量超过并发会排队等待；[普通转码](https://help.aliyun.com/zh/mps/media-transcoding)另说明转码管道默认并发 200，且不保证并发能力、受资源情况影响。容量规划按[管道概述](https://help.aliyun.com/zh/mps/piping-overview)当前表格与任务类型核对，不要把任何数值当成硬承诺。
- 出现 `The resource "Pipeline" quota has been used up` 时，优先判断为管道配额已用完，而不是输入输出字段错误。先确认是否应复用已有管道或减少重复创建，再按[管道管理](https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk)指引提交工单申请管道数量配额；不要用改名或暂停现有管道来“释放”配额。
- 作业长期未执行时，先检查管道 `State` 是否为 `Paused`，再区分配额、权限和作业状态；需要更高配额时走官方工单流程，不要只重复提交作业。
- MNS 通知失败或角色缺失时，先核对 `NotifyConfig` 的 `Topic`/`QueueName` 是否存在、RAM 角色授权是否有效；这些属于依赖配置，不是转码模板参数问题。

## 易错边界

- 不要混用 `Fn::GetAtt` 属性：Pipeline 的官方输出是 `PipelineId`，不是管道名称或资源逻辑 ID。
- `Speed` 与 `SpeedLevel` 不是同一属性的不同写法；专项管道采用前确认适用任务类型和级别要求。
- 配额错误、管道暂停和权限问题都可能表现为作业未完成；排查时分别核对配额、状态、RAM 角色和 MNS 授权，不要只修改转码参数。

## 官方资料

- [`ALIYUN::MPS::Pipeline` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)
- [MPS 管道概述与使用限制](https://help.aliyun.com/zh/mps/piping-overview)
- [MPS 管道管理](https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk)
- [MPS 参数详情](https://help.aliyun.com/zh/mps/developer-reference/parameter-details)
