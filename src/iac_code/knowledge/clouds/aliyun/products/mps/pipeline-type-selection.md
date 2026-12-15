# 创建管道时定型管道类型

产品入口：[媒体处理 MPS](knowledge://clouds/aliyun/products/mps/mps.md)。本页说明 `ALIYUN::MPS::Pipeline` 创建期的类型选型：何时必须显式设置 `Speed`、各取值对应的业务处理类型、默认值生效条件、创建期配置交付的边界，以及类型选错后的新建或替换评估。资源必填属性、作业配置与配额判断见产品入口。

## 何时必须在创建前定型

- 在模板中新建管道（而非复用已有管道 ID），并计划提交倍速转码、窄带高清、智能审核、视频 DNA、语音转文字等专项作业时，必须在创建前按处理类型选定 `Speed`；只做普通转码时可使用标准管道。
- 官方 schema 对 `Speed`、`SpeedLevel` 标注「允许更新：否」，`Name`、`Role`、`State`、`NotifyConfig` 标注可更新（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。类型与级别是创建期一次性决策，不是可后续调整的开关，「先建管道、后改类型」不成立。
- 管道类型决定该管道提供的处理类别，创建后再发现类型不符，只能新建正确类型的管道或替换原管道，并连带调整引用该管道 ID 的作业。

## Speed 取值与业务处理类型对照

官方 ROS 资源文档列出的全部取值与含义（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）：

| `Speed` 取值 | 对应处理类型 |
| --- | --- |
| `Boost` | 倍速转码管道 |
| `Standard`（默认值） | 标准管道，普通转码 |
| `NarrowBandHDV2` | 窄带高清 2.0 管道 |
| `AIVideoCover` | 智能截图管道 |
| `AIVideoFPShot` | 视频 DNA 管道 |
| `AIVideoCensor` | 智能审核管道 |
| `AIVideoMCU` | 智能标签管道 |
| `AIVideoSummary` | 视频摘要管道 |
| `AIVideoPorn` | 视频鉴黄管道 |
| `AIAudioKWS` | 音频关键字识别管道 |
| `AIAudioASR` | 语音转文字管道 |

以待提交作业的处理类型对照上表，一次性写入 `Speed`：倍速转码选 `Boost`，窄带高清 2.0 选 `NarrowBandHDV2`，智能审核选 `AIVideoCensor`，视频 DNA 选 `AIVideoFPShot`，语音转文字选 `AIAudioASR`。不要把产品能力名或作业模板名直接当作 `Speed` 取值。

## 默认值生效条件

- `Speed` 是可选属性，省略不会触发必填校验失败，而是按默认值 `Standard` 创建标准管道：省略属性等于选择了标准管道。
- 默认值不会自动匹配作业类型。计划提交专项作业却漏设 `Speed`，创建阶段不报错，问题会延迟到作业环节才暴露，这是创建期最常见的选型失误。对处理类型有明确要求时显式写入，最短局部片段如 `"Speed": "AIVideoCensor"`。普通转码或调用方未指定类型时，省略 `Speed` 即为正确配置，不要为表达「创建期定型」而显式补写 `Standard` 或其他未被要求的属性。

## SpeedLevel 是级别，不是类型

- `SpeedLevel` 为 Integer 管道级别，ROS 资源文档未给取值范围，GetResourceType 属性摘要给出 1~3（摘录口径，完整约束以官方资源定义为准）；它与 `Speed` 表达不同维度，不能互相替代，同样创建后不可更新，需要时一并在此时定型。
- 各级别与具体管道类型的适配关系当前官方摘录未给出；需要确认时查官方管道文档与控制台（[管道管理](https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk)），不要凭推断填写。

## 创建前的决策步骤

1. 列出计划经该管道提交的作业处理类型（普通转码、倍速转码、窄带高清或某项 AI 视频/音频能力）。
2. 按上表确定 `Speed` 并显式写入，不依赖默认值表达专项处理需求。
3. 官方 schema 未说明不同专项处理能否共用同一管道；涉及多类专项能力时按处理类型分别规划管道，或先向产品文档/工单确认，不要推断混用能力。
4. 需要时确定 `SpeedLevel`，再创建管道，随后让作业引用其 `PipelineId`。

## 选错类型后的新建或替换评估

1. 确认现管道 `Speed`/`SpeedLevel` 与目标作业类型不匹配后，不要尝试原地更新；新建正确类型的管道或替换原管道，两种路径都会产生新的管道 ID。
2. 逐项核对引用旧管道 ID 的下游（作业、栈输出、外部系统）并同步调整：`ALIYUN::MPS::TranscodeJob` 的 `PipelineId` 必填且全部属性不可更新（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)），改指新管道意味着作业同样按新建或替换处理，模板更新不能改变已提交作业的管道归属。
3. 迁移旧管道上的通知与授权配置（`NotifyConfig`、`Role`）；模板输出中取管道 ID 的 `Fn::GetAtt` 也要指向新声明的资源逻辑 ID，避免下游继续引用旧 ID（引用与条件的逐项核对见[引用管道 ID 与条件生效](knowledge://clouds/aliyun/products/mps/pipeline-id-and-conditions.md)）。
4. 评估旧管道中排队或运行中的作业，确认存量作业处理完毕后再决定是否移除旧管道，避免遗留不再使用的管道。

## 创建期配置交付的边界

- schema 的「必须：否」只表示服务侧可缺省或有默认值（如 `Speed` 缺省即 `Standard`），不表示调用方已承诺交付的输入可以漏接。调用方逐项交付配置时，每个交付项各建一个无 `Default` 的必填参数并被资源属性逐项引用（必填的表达与参数字段最小化见[引用管道 ID 与条件生效](knowledge://clouds/aliyun/products/mps/pipeline-id-and-conditions.md)），也不要用输入参数或管道名称替代 `PipelineId` 返回值；未约定交付的可选属性仍不默认补齐。
- 参数类型按官方属性类型映射：`Name`、`Speed`、`State`、`Role` 用 String；`SpeedLevel` 是 Integer，用 `Number` 参数承载；`NotifyConfig` 是 Map，用 `Json` 参数承载（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)、[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方给定其余参数的命名规则时按规则逐项命名；已指定专用参数的属性不再另设重复参数。

## 易错边界

- 漏填 `Speed` 落到默认 `Standard`，或误以为创建后还能改类型与级别；两者都只能在创建前避免。
- 把 schema 可选当成可以漏接调用方已交付的配置项，或走向另一极端把全部可写属性都默认补成参数；两者都偏离调用方实际交付清单。
- 只换管道不改作业引用，作业的 `PipelineId` 仍指向旧管道。
- 用 `State` 补救类型错误：`Paused` 仅暂停作业调度、`Active` 恢复调度，与管道类型无关（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- 把 `SpeedLevel` 当类型、把 `Speed` 当并发或速度数值都是误读；并发与配额问题见产品入口的管道操作判断。
- 复用外部维护的管道时，提交专项作业前先通过控制台或管道管理接口确认其实际类型（[管道管理](https://help.aliyun.com/zh/mps/developer-reference/manage-mps-queues-by-using-go-sdk)），不要仅凭管道名称推断类型。
