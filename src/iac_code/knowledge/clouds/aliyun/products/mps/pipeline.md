# 管理 MPS 管道与队列

返回产品入口：[媒体处理 MPS](knowledge://clouds/aliyun/products/mps/mps.md)。

## 产品能力

`ALIYUN::MPS::Pipeline` 创建 MPS 管道（队列），转码作业在管道中排队调度。官方输出属性为 `PipelineId`，供同栈作业引用或写入模板输出。资源定义见 [ALIYUN::MPS::Pipeline](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)。

## 操作决策

- **是否声明资源**：复用已有管道时不声明 Pipeline，由调用方提供管道 ID；需要随栈创建、修改或回收队列时才声明。同栈作业取管道 ID 用 `Fn::GetAtt` 的 `PipelineId`，不要假设 `Ref` 管道资源即返回该 ID。
- **命名**：`Name` 必填，可含字母、数字及连字符（`-`）等特殊字符，最长 128 字节（按编码后字节计）；官方示例的名称说明还要求不能以特殊字符开头。
- **类型与级别**：`Speed` 常见取值包括 `Standard`（官方默认标准管道）、`Boost`（倍速转码）、`NarrowBandHDV2`（窄带高清 2.0）、`AIVideoCover`（智能截图）；官方资源页还列出其他智能管道类型，常见列表不是穷尽枚举。`SpeedLevel` 在 GetResourceType 摘要中为 1~3；官方资源页未展开它与 `Speed` 的配套关系，启用前按目标 schema 复核。用户明确指定的类型或级别须显式写入，即使等于服务默认值。
- **调度状态**：`State` 取 `Active`（管道开启，作业可被 MPS 调度执行）或 `Paused`（管道暂停）；未要求时不写，有暂停调度等明确诉求时再设置。
- **完成通知**：需要作业完成通知时配置 `NotifyConfig`，子字段为 `Topic`（轻量消息队列原 MNS 的主题名称）和 `QueueName`（队列名称），二者在官方定义中均为可选字符串；按实际通知目标填写，不凭 MNS API 记忆猜测其他子字段。
- **授权**：`Role` 为当前 RAM 用户关联的角色，可在 RAM 控制台 Identities > Roles 查看；完整取值格式以官方定义为准。

## 资源依赖

- 下游 `ALIYUN::MPS::TranscodeJob` 经 `PipelineId` 依赖本管道，写法见[提交 MPS 转码作业](knowledge://clouds/aliyun/products/mps/transcode-job.md)。
- `NotifyConfig` 依赖已就绪的轻量消息队列（原 MNS）主题/队列，`Role` 依赖已存在的 RAM 角色；这些配套资源不由 Pipeline 自动创建。

## 易错边界

- `Speed` 是管道类型，`SpeedLevel` 是级别，二者不可混淆；取值大小写须与官方一致。
- 官方 ROS 定义中 Pipeline 仅 `Name` 必填，勿凭 MPS OpenAPI 记忆改判必填性。
- `Fn::GetAtt` 仅可取官方输出属性 `PipelineId`，不要虚构其他输出属性。
- 未要求时不主动补齐 `Speed`/`SpeedLevel`/`State`/`NotifyConfig`/`Role` 等可选属性；用户明确指定的取值即使等于默认值也显式写入。
