# 项目与集群的关联及字段边界

返回主入口：[实时计算（FOAS）ROS 资源参考](knowledge://clouds/aliyun/products/foas/foas.md)。

本专题适用于声明 `ALIYUN::FOAS::Project` 并关联共享或独享集群，以及核对两类资源的字段与输出边界。官方依据：[ALIYUN::FOAS::Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542)。

## 项目用途与关联方式

`ALIYUN::FOAS::Project` 创建实时计算项目，必填 `DeployType`、`ManagerIds`、`Name`。

- `DeployType`：`AllowedValues` 仅 `cell`（独享集群）与 `public`（共享集群），决定关联方式。
- 独享（`cell`）：通过 `ClusterId`（string，可选）绑定独享集群。同模板声明集群时，用 `Fn::GetAtt` 绑定并建立隐式依赖；复用已有集群时直接写入其集群 ID。最短绑定片段：

```json
"ClusterId": { "Fn::GetAtt": ["<ClusterLogicalId>", "ClusterId"] }
```

- 共享（`public`）：`OrderId`（string，可选）官方语义为共享集群的订单 ID（Order Id of Shared cluster），官方资料未声明项目侧存在类似集群 `Order`/`OrderId` 的互斥约束，不据此推断可同时填写 `ClusterId` 与 `OrderId`；共享场景不要新建 `ALIYUN::FOAS::Cluster`，下单决策见[集群下单与复用选型](knowledge://clouds/aliyun/products/foas/cluster-order-selection.md)。
- `ClusterId`、`OrderId` 在 schema 中均标记可选，它们与 `DeployType` 取值之间的条件配套关系现有官方资料未完整给出，不得臆断为硬性条件必填；需要时查询 ROS `GetResourceType` 官方 schema 确认，也不把某种场景写法推广为全局限制。

## 跨资源字段边界

- `ManagerIds`：英文逗号分隔的账号 ID 字符串，不是 JSON 列表；不得凭字段名推断类型或嵌套层级。
- `Name`（项目）与 `ClusterName`（集群）共用同一命名正则（见主入口集群关键约束）：大写字母、连字符或数字开头均不合法；二者分属不同资源，字段名不可互换。
- `Description`：集群必填，项目可选，不要按项目经验省略集群描述。
- `OrderId` 语义对比：集群侧与 `Order` 互斥，且既是可选属性也是合法输出；项目侧仅指共享集群订单，只是属性、不是输出，不能互相套用。
- `Ref` 可指向已声明资源、参数或支持的伪参数；`Fn::GetAtt` 只能取已声明资源输出列表内的属性，二者合法目标不同。`Ref` 作用于资源的返回语义现有官方资料未给出，需要时查询官方 schema，不臆断。

## 输出边界

- 项目可用输出仅 `State`；不得对项目用 `Fn::GetAtt` 取 `OrderId` 或其他未列出属性。
- 集群的合法输出列表与取订单 ID 的写法见[集群下单与复用选型](knowledge://clouds/aliyun/products/foas/cluster-order-selection.md)；不要臆造未列出的属性名。
