# 配置灵骏云上连接

`ALIYUN::Eflo::Vcc` 创建灵骏云上连接（VCC），把一个已存在的灵骏 VPD 接入云上网络。本页整理连接方式选择、复用既有资源与接管已购订阅的操作决策。字段、条件必填与输出以官方 ROS 资源 schema 为准（[ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)、[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。

## 何时采用

- 直连 VPC：灵骏 VPD 与指定 VPC 互通，选 `ConnectionType: VPC`。
- 经 CEN 连接：需要通过云企业网打通网络时选 `ConnectionType: CENTR`，并提供既有 CEN 实例 `CenId`；CEN 属于其他账号时再提供 `CenOwnerId`。
- 新购连接：不填写输入属性 `VccId` 时，CreateVcc 会下单新购连接。
- 接管已购订阅：已有“已购买、未配置”的包年包月 VCC 时，用输入属性 `VccId` 指定该实例，资源仅完成配置，避免重复下单；删除不退还已购订阅（官方摘录在此截断，完整退订与费用语义以官方资源定义为准）。

## 依赖什么

- Vcc 不创建 VPD、VPC、vSwitch、CEN，只消费这些既有资源或同栈其他资源的输出。
- `VpdId` 是要连接的既有灵骏 VPD。Vcc 不创建、不拥有该 VPD；如需新建 VPD，先由其他方式创建后再引用。
- `VpcId`、`VSwitchId`、`ZoneId` 分别是连接使用的 VPC、指定可用区下的 vSwitch 与灵骏连接所在可用区，由调用方提供有效取值或经模板内已声明资源引用。
- `CenId` 是 `ConnectionType: CENTR` 时必填的既有 CEN 实例 ID；`VPC` 模式不需要。
- `VccName`、`BgpCidr`、`Bandwidth` 分别为连接名称、互联网络 CIDR 网段与带宽，均为必填。
- 属性中用 `Ref` / `Fn::GetAtt` 引用其他已声明资源即形成隐式创建依赖；仅当确有创建顺序要求且没有属性引用时，才显式写 `DependsOn`。

## 关键配置判断

- `Bandwidth` 为必填整数，范围 1000–400000，单位 Mbps。变更带宽触发资源替换，且本资源不编排升配订单；调整带宽要按替换重建规划，不能当作原地升配处理。
- `ConnectionType` 必填，官方约束取值为 `VPC`、`CENTR`。选择 `CENTR` 时逐项补齐 `CenId`（跨账号再加 `CenOwnerId`）；选择 `VPC` 时不要带入 CEN 属性。
- `BgpCidr` 为必填非空字符串，按网络规划提供互联网络的 CIDR 网段。
- 按需启用的可选能力：`AccessCouldService` 控制是否启用云服务访问，`BgpAsn` 为 BGP 自治系统号，`Description`、`ResourceGroupId` 分别用于创建时的描述与资源组归属；`Tags` 创建时最多 20 个，每项含 `Key`、`Value`，截断处的完整结构以官方定义为准。
- 输出仅 `VccId`，经 `Fn::GetAtt` 获取。注意同名不同义：输入属性 `VccId` 用于接管既有订阅实例，输出属性 `VccId` 是创建或配置完成后返回的连接 ID。

## 容易踩什么坑

- 官方拼写是 `AccessCouldService`，不是 `AccessCloudService`；按直觉“纠正”会导致属性不被识别。
- `CENTR` 漏配 `CenId` 违反条件必填；`VPC` 模式误配 CEN 属性是无效组合。
- `VpcId`、`VSwitchId`、`VpdId`、`ZoneId` 均为既有资源标识，Vcc 不创建这些资源，取值有效性由调用方保证。
- `Bandwidth` 变更是替换型操作，未评估连接重建影响前不要随手调整。
- 不要向 Vcc 获取 `VccId` 之外的输出属性；Vcc 的 `Tags` 创建上限是 20，与 Cluster 的 21 不同。

## 官方来源

- [ROS ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)：`ALIYUN::Eflo::Vcc` 必填属性、`Bandwidth` 范围与替换语义、`ConnectionType` 取值、`CenId` 条件必填、`VccId` 输入/输出语义与标签上限的快照来源。
- 官方摘录截断的退订费用等语义，经 ROS `GetResourceType`（API 版本 2019-09-10）或对应资源文档核对后再下结论。
