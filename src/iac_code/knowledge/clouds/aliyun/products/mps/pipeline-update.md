# MPS 管道增量更新与配置保留

返回[媒体处理 MPS 产品入口](knowledge://clouds/aliyun/products/mps/mps.md)。本页面向已纳入 ROS 模板统一管理的 `ALIYUN::MPS::Pipeline` 的后续更新：只改被请求的字段，其余既有配置原样保留。新建与复用选型、管道标识与引用一致性、容量与配额见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)；字段级定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)为准。

## 可变更范围与保留规则

- 可变更范围以官方“允许更新”列为准：`Name`、`Role`、`State`（`Active`/`Paused`），以及 `NotifyConfig` 中的 `Topic`、`QueueName`；这些字段可原地变更，不触发管道替换，`PipelineId` 不变，既有引用无需调整。`Speed`、`SpeedLevel` 不允许更新（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- 不可更新字段必须原值保留：原模板已声明的保留原值，未声明的保持不声明，不要顺手补默认值或改写成其他类型。仅调整调度状态时只改 `State`；仅调整消息通知时只改被请求的 `Topic` 或 `QueueName`，重写 `NotifyConfig` 时不要清空未请求的子字段；其余配置保持原值。改变管道类型或级别需按新建管道、迁移作业引用或替换资源评估，不要假设原地修改可行（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- 保留范围只覆盖本次未请求的部分：调用方本次明确给出的资源逻辑 ID、参数名、属性绑定与引用目标属于请求内容，必须按调用方落实，并同步更新指向它们的下游引用，不能以“保留既有配置”为由沿用旧标识或旧绑定；若落实意味着更换既有逻辑 ID，先按下面的替换影响评估再执行。管道标识的三层含义见[管道创建、复用与调度](knowledge://clouds/aliyun/products/mps/pipeline-setup.md)。

## 最小差异更新

- 最小差异更新：以现有模板为基线，先读原模板、定位明确请求的字段，只改这些字段。同一管道资源的其他属性及其 `Ref`/`Fn::GetAtt` 表达式、参数绑定保持原样；未请求的其他资源、参数（名称、类型、默认值、AllowedValues、NoEcho 等）、输出以及条件、依赖、元数据一律不改、不删、不重排。不要把更新执行成“重新生成一份最小模板”，那会丢掉既有通知、授权和调度配置。
- 改绑输入只改引用表达式：把属性改绑到另一输入时只改该属性的引用表达式；原有参数声明即使不再被引用也保留，除非明确要求删除。逐资源核对显式绑定、其余参数与下游引用，不要把另一资源或参数的输入误接到本资源。
- 启用条件按请求改绑，优先复用既有条件：要求管道仅在已有判断成立时创建时，把资源 `Condition` 指向模板中语义匹配的既有条件名，不为同一判断新增重复条件或改动其他条件定义；暴露该管道 ID 的输出必须与资源同条件，否则条件不成立时输出引用未创建的资源。未请求的条件、参数和其他输出保持原样；条件语义按 ROS 模板语法 `Conditions`/`Condition` 定义核对。
- 不要擅自重命名既有资源逻辑 ID、参数名或输出名：管道逻辑 ID 改名等于移除旧声明并新增资源，旧管道被释放、新管道获得新 `PipelineId`；参数或输出改名会破坏调用方显式绑定与下游 `Ref`/`Fn::GetAtt` 引用。
- 更新前用更改集预览（`CreateChangeSet` 的 `ChangeSetType=UPDATE` 生成预览，`GetChangeSet` 读取 `Changes`，确认后 `ExecuteChangeSet` 才生效）：目标管道应 `Action=Modify` 且 `Replacement=False`（原地更新、物理 ID 不变），无意外 `Add`/`Remove`；`Replacement=True` 表示创建新资源并删除旧资源、物理 ID 变化，`Conditional` 表示可能替换（目标值来自 `Ref`/`Fn::GetAtt` 时 `Evaluation=Dynamic`），不能当作“不会替换”。更改集只列资源变更，参数、输出、条件的增删改须另按原模板逐项核对，字段解读与核对步骤见[转码作业提交、配置迁移与排查](knowledge://clouds/aliyun/products/mps/transcode-job.md)（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)、[更改集数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)）。

## 替换影响与引用迁移

- 替换的影响要在改动前说明：改 `Speed`/`SpeedLevel` 触发资源替换，新管道获得新的 `PipelineId`，旧 ID 不能假设继续有效。受影响方：同栈 `ALIYUN::MPS::TranscodeJob` 对 `PipelineId` 的 `Fn::GetAtt` 引用（作业属性不可原地更新，迁移引用通常意味着新建作业并在新管道重新排队，需评估重复转码成本与输出覆盖，作业侧的可改范围、保留规则与更改集核对见[转码作业提交、配置迁移与排查](knowledge://clouds/aliyun/products/mps/transcode-job.md)）、模板输出中暴露的管道 ID、经 String 参数或外部系统持有的旧管道 ID（需同步更新，否则引用悬空）、旧管道上已入队或暂停中的作业；旧管道上的 MNS 通知绑定与 RAM 角色关联不会自动迁移。动手前列出这些引用和迁移步骤，确认可迁移、成本可接受后再执行，不要为了改状态或通知触发替换（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)、[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。

## 交付前逐项核对

- 交付前逐项对照原模板核对差异，给出三份清单：变更字段（仅限本次请求涉及的可更新字段）、保留字段（`Speed`/`SpeedLevel` 原值及其余全部未请求属性）、受影响引用（`PipelineId` 的各消费方；原地更新时应为空）。确认未请求的资源、参数和输出与原模板完全一致；暴露管道 ID 的输出仍用 `Fn::GetAtt` 读取 `PipelineId`，没有被输入参数或管道名称替代。先保证可改范围与保留规则正确，再评估替换引发重复转码的成本。

## 官方资料

- [`ALIYUN::MPS::Pipeline` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)
- [`ALIYUN::MPS::TranscodeJob` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)
- [ROS 更改集数据结构](https://help.aliyun.com/zh/ros/user-guide/data-structures)
- [使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)
