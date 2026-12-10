# 云消息队列 RabbitMQ 版（AMQP）

云消息队列 RabbitMQ 版（消息队列 RabbitMQ 版）是阿里云基于 AMQP 0-9-1 协议、高可用分布式存储架构实现的托管消息服务，兼容开源 RabbitMQ 客户端，用于业务异步解耦、削峰填谷与可靠消息传递（[产品概述](https://help.aliyun.com/zh/apsaramq-for-rabbitmq/product-overview/what-is-apsaramq-for-rabbitmq)）。本页是 ROS 原生模板（JSON/YAML）的产品入口：`ALIYUN::AMQP::Instance` 交付实例，`ALIYUN::AMQP::VirtualHost` 在实例内交付虚拟主机（vhost），`ALIYUN::AMQP::Queue` 在实例的指定 vhost 下交付队列，配置均位于各资源的 `Properties` 下。

相关导航：

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 核心选型

- **实例系列与计费**：`InstanceType` 分 `professional`（专业版）、`enterprise`（企业版）、`vip`（铂金版），系列决定可用 TPS 档位、队列容量、存储与消息轨迹能力；新购只支持订阅（包年包月）计费。先定系列，再按[购买与配置实例](knowledge://clouds/aliyun/products/amqp/instance-provisioning.md)核对档位区间、步长与公网/轨迹开通条件（[Instance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864)）。
- **资源归属**：队列必须挂在实例内真实存在的 vhost 下。复用已有实例还是同栈新建，决定 `InstanceId`、`VirtualHost` 的取值来源与依赖写法，见[复用已有资源与同栈创建](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)。
- **队列行为**：死信转发、消息 TTL、自动删除/过期、排他队列、优先级都是可选能力，按业务需要开启，判断见[创建与管理队列](knowledge://clouds/aliyun/products/amqp/queue-operations.md)（[Queue schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-queue#concept-590b850)）。

## 关键约束

- 新购实例不支持按量付费，应使用 `PrePaid`/`Subscription` 等订阅取值；订阅实例必填 `InstanceType`。`PayType` 枚举接受后付费别名不代表产品支持新购后付费（[Instance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864)）。
- `ALIYUN::AMQP::Queue` 必填 `InstanceId`、`QueueName`、`VirtualHost`，且 vhost 必须属于同一实例（[Queue schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-queue#concept-590b850)）。
- 条件必填与条件生效：`SupportTracing` 为 `true` 时必填 `TracingStorageTime`；`MaxEipTps` 仅在 `SupportEip` 为 `true` 时生效，细节见实例专题。
- `MaxLength` 当前版本不支持，不要写入模板；`MaximumPriority` 的帮助页与 schema 描述冲突，填写前确认目标实例是否已开通，见队列专题。
- `Fn::GetAtt` 取队列只能取 `QueueName`，`InstanceId` 是输入属性而非返回属性；实例与 vhost 的返回属性全集见[依赖专题](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)。

## 实际操作判断

- 同栈创建时用 `Fn::GetAtt` 串联 Instance → VirtualHost → Queue，属性引用建立隐式依赖；复用已有资源时用参数传入真实 ID 与名称，不要对未声明资源取属性。两种场景的写法与条件化创建见[复用已有资源与同栈创建](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)。
- 只写任务要求、必填或条件必填的属性，不主动补齐可选默认值；用户明确指定的模式、版本或规格须落实到对应 ROS 属性，即使等于服务默认值。条件必填触发值缺失时的取舍见依赖专题。
- 单个任务只使用部分资源（如仅实例、或仅引用既有实例的队列）不代表产品不支持其他资源或场景，不得把场景选择推广为产品全局限制。
- 交付前按[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)完成通用结构与引用校验，并逐项核对本产品特有约束：必填与条件必填齐全、取值满足系列联动的区间与步长、未写入 `MaxLength`、`Fn::GetAtt` 目标在各资源合法返回属性内。会话提供云端工具时以 ROS `ValidateTemplate` 通过为验证标准；未提供或接口临时不可用时完成本地校验，并在交付说明中如实说明未执行云端校验，不得虚构结果。
- 本页与专题未覆盖或存在版本差异的字段，按当前会话实际提供的工具查官方 schema（ROS `GetResourceType`）或资源文档核实，未提供的工具不要尝试调用；查询工具不可用或仅遇瞬时故障（短暂等待后对同一调用重试一次仍失败）时，改用本页已验证约束与随任务提供的离线官方知识，未确认字段显式标注待核实，不得凭记忆推断或把临时失败当作产品不支持。帮助页与 schema 冲突时，以目标实例实际可购、可开通的能力为准。
