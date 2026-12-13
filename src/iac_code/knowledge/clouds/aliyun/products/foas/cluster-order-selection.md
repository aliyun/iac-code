# 集群下单与复用选型（实时计算 FOAS）

返回主入口：[实时计算（FOAS）ROS 资源参考](knowledge://clouds/aliyun/products/foas/foas.md)。

本专题适用于在 ROS 模板中声明 `ALIYUN::FOAS::Cluster` 时的下单决策：要不要建集群、复用订单还是新购、付费模式与容量怎么选。官方依据：[ALIYUN::FOAS::Cluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380)；属性完整定义以该文档与 ROS `GetResourceType` 为准。

## 第一步：共享还是独享

- `ALIYUN::FOAS::Cluster` 仅为独享模式订单创建集群。共享场景不应新建集群：项目 `DeployType` 取 `public`，用共享集群订单 `OrderId` 关联已有共享集群。
- 独享场景（项目 `DeployType` 取 `cell`）若复用已有独享集群，把已有 `ClusterId` 传给项目即可，无需声明集群资源；已有可用集群或订单时优先复用，不必新建。
- 确需新建独享集群时，才进入下面的订单来源决策；项目侧绑定方式见[项目与集群的关联及字段边界](knowledge://clouds/aliyun/products/foas/project-cluster-binding.md)。

## 第二步：复用已有订单还是新购

- `OrderId`（string）与 `Order`（map）互斥，只能指定其一；官方建议使用 `OrderId`，并标注不建议使用 `Order`。同时填写两者违反官方互斥约束。
- 已有独享模式订单时优先复用：只写 `OrderId` 指向已有订单 ID，不触发新购，避免重复下单产生费用；该属性不允许更新。
- 确无可复用订单时才用 `Order` 新购，不写 `OrderId`；`Order` 整体标记允许更新，但其内部子字段另有更新边界（见下文）。
- 不要为“都留接口”而同时声明两个属性，也不要把两者都写成参数引用同时传入——互斥约束针对属性本身，与值是否来自参数无关。

以下两种 `Properties` 局部写法只能选其一，不得同时写入（占位符，参数由调用方提供）：

```json
"OrderId": { "Ref": "<ExistingOrderIdParam>" }
```

```json
"Order": {
  "PayModel": "pre",
  "Period": 6,
  "MasterSpec": "Ecs_4c16g",
  "MasterNumber": 3,
  "SlaveSpec": "Ecs_8c32g",
  "SlaveNumber": 2
}
```

## 新购前置条件（用 Order 前必须确认）

1. 服务角色 `StreamDefaultRole` 必须已被授予 `AliyunBSSFullAccess` 策略，否则无法完成下单。
2. 订单创建后不能取消。下单尤其是预付费下单前，先与需求方确认规格、数量、时长与费用，不要把下单当作可撤销的尝试；漏查这两点可能造成无法退回的费用损失。

## 第三步：付费模式与购买时长

- `Order.PayModel` 默认 `post`（按量付费），取 `pre` 表示预付费。
- 仅选 `pre` 时才需配套 `Order.Period`：购买时长，单位月，取值 1~12，默认 1；不显式写 `Period` 会按默认 1 个月下单，可能与预期不符。按量付费不需要 `Period`。
- `PayModel` 与 `Period` 均不允许更新，付费方式与时长必须在下单前定好；不可取消的费用风险见上方新购前置条件。

## 新购容量选择（Order 子字段）

影响下单成败与费用的子字段（完整定义见上方官方文档或 ROS `GetResourceType`）：

- `MasterSpec`（必填）：Master 机器型号，常见示例 `Ecs_4c16g`；允许更新。
- `SlaveSpec`（必填）：Slave 机器型号，常见示例 `Ecs_8c32g`；不允许更新。
- `MasterNumber`：仅支持 1 台或 3 台，默认 3；不允许更新。
- `SlaveNumber`：取值 2~1000，默认 2；允许更新。

规格取值仅为常见示例，不是完整枚举或校验白名单；`Order` 内允许更新的仅 `MasterSpec` 与 `SlaveNumber`，扩缩容与改规格的可行性要按此评估。

## 依赖与排查

- 外部依赖的更新边界：`OssBucket` 不允许更新，`VSwitchId` 允许更新；两者指向调用方已有资源（依赖说明见主入口），新购还依赖上述 RAM 角色授权。
- 项目绑定集群：项目 `ClusterId` 写 `{"Fn::GetAtt": ["<ClusterLogicalId>", "ClusterId"]}` 引用同栈集群，形成依赖。
- `Fn::GetAtt` 合法输出：`ClusterId`、`EngineVersions`、`MasterInstanceInfos`、`OrderId`、`SecurityGroupId`、`SlaveInstanceInfos`、`State`、`VSwitchIds`。无论复用还是新购，都可用 `{"Fn::GetAtt": ["<ClusterLogicalId>", "OrderId"]}` 取订单 ID；不得取未列出的属性名。

## 容易踩的坑

- 共享场景误建集群：Cluster 只服务独享模式订单，共享需求应走项目 `public` 加共享订单，而不是新建集群。
- 同时填写 `Order` 与 `OrderId`：违反“只能指定其一”的官方约束，两者都引用参数同时传入同样违反。
- 未授权直接新购：`StreamDefaultRole` 缺少 `AliyunBSSFullAccess` 时下单失败。
- 未评估风险就下预付费订单：订单不能取消，`Period` 缺省按 1 个月计，可能造成费用损失。
