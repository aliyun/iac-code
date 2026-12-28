# 绑定 Kafka 外部输入与固定取值

调用方要求外部输入时，创建资源和数据源均使用参数。给定唯一取值时用 `AllowedValues` 限定，明确要求字面量时才直接写值。

## 依赖与规则

- 外部输入用 `Ref` 绑定无默认值参数（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 调用方列出属性名或要求「另传」只指定资源属性，不等于已为参数命名；只有明确写出「参数 X」或「参数名为 X」时，`X` 才是独立参数名。
- 未被明确命名的属性参数按「资源逻辑 ID+属性原名」无分隔符拼接，下游 `Ref` 同名使用；参数名恰与属性名相同，通常是漏了逻辑 ID 前缀。
- 逐个属性回读 `Ref` 目标，防误用另一输入：业务属性只绑定承接该属性取值的参数；调用方未明确跨绑定时，不指向其他资源的输入。启用/暂停、交付开关一类只做条件判断的参数参与 `Conditions` 控制资源与输出是否生效，不作为业务属性取值来源。
- 若调用方同时给出唯一业务取值，该属性仍按外部输入参数化，并将取值写入 `AllowedValues`，不要改成资源字面量；只有明确要求固定字面量时才直接写值。
- `Required` 是参数级元数据，仅影响控制台前端必填标识、不参与模板校验；调用方写「必填参数 X」或「无默认值的必填参数」时，先落为声明参数、不写 `Default` 并保持 `Ref` 绑定，不因此额外写 `Required`，仅当调用方明确指定该字段及取值时才写。
- 业务限定取值写参数 `AllowedValues`，成员类型与参数类型一致。
- 类型随属性定义：`DeployType`/`DiskSize`/`PartitionNum` 用 Number，`DiskType`/`IoMaxSpec`/`PayType`/`SpecType`/`InstanceId`/`RefreshOptions` 用 String，对象/列表用 Json；对应资源定义见[ALIYUN::KAFKA::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[DATASOURCE::KAFKA::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。数据源 `RefreshOptions` 的完整取值与栈更新判定见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)，参数侧不自行扩值。

## 参数命名示例

- 示例：逻辑 ID `A`、属性 `Foo` 未给参数名→`AFoo`；调用方明确写「参数 `Bar` 传入 `Foo`」→`Bar`。
- 「另传」不表示未列出的必填属性可以写成字面量；若调用方还要求外部输入，它们同样参数化。
