# 轻量消息队列（原 MNS）SMQ

轻量消息队列（原 MNS，Simple Message Queue (formerly MNS)，现称 SMQ）是阿里云的分布式消息服务，用于在应用的分布式组件之间传递数据与通知消息，构建松耦合、可弹性扩展的系统，支持队列模型与主题模型（[什么是轻量消息队列](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)、[产品主页](https://help.aliyun.com/zh/mns/)）。本页面向用 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）编排队列的场景，覆盖 `ALIYUN::MNS::Queue`（创建并管理队列）与 `DATASOURCE::MNS::Queue`（只读查询已有队列）；主题模型的 ROS 资源不在本页范围内。

## 核心选型

- **新建队列、生命周期随栈管理**：用 `ALIYUN::MNS::Queue`，`Properties.QueueName` 必填。延迟投递、消息生命周期、消费保护、死信策略与标签的配置判断见[创建队列与配置消息行为](knowledge://clouds/aliyun/products/mns/queue-create.md)。
- **复用已有队列或读取运行态信息**：用 `DATASOURCE::MNS::Queue` 按 `Properties.QueueName` 只读查询一个已存在的队列，不创建、不修改队列。栈外复用与同栈创建后查询的引用写法、栈更新刷新策略见[查询已有队列与读取运行状态](knowledge://clouds/aliyun/products/mns/queue-query.md)。
- **按输出能力决定资源组合**：消息统计、时间戳与内网访问地址只能由数据源输出提供；“创建后回读运行态”要组合两类资源，同栈先建后查的依赖写法见查询专题。
- **按环境在创建与复用之间切换**：用 `Conditions` 按参数值选择资源，资源与引用它的输出绑定同一条件，做法见查询专题的“按条件切换复用与创建”。

## 关键约束与操作判断

- 字段类型、范围与枚举以官方资源定义为准（[ALIYUN::MNS::Queue](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)、[DATASOURCE::MNS::Queue](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)）；结构化约束（Range / Length / AllowedValues）与截断的自然语言描述不一致时，以结构化约束为准。摘要未覆盖的子字段不得凭字段名或 API/SDK 参数推断 ROS 属性层级与取值，核对顺序、工具选择与瞬时故障判断见[核对队列字段与官方定义](knowledge://clouds/aliyun/products/mns/field-verification.md)。
- 同名属性方向不同：`DelaySeconds`、`VisibilityTimeout` 等在创建资源上是可写配置，在数据源上是只读回显；两类资源的 `Fn::GetAtt` 输出列表不可混用，取属性前先确认它属于目标资源的输出列表。
- 数据源查询的前提是目标队列已存在；离线 JSON / schema 核对只证明模板结构与字段约束，不证明云端库存、权限、部署结果或运行时健康。

## 通用 ROS 规则入口

条件部署、`Ref` / `Fn::GetAtt` / `Outputs` 等通用函数与模板规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数定义与元数据（`AssociationProperty`、`AssociationPropertyMetadata`、`Label`、分组）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。用户明确约束与通用指南或本页示例不一致时，以用户明确约束为准。
