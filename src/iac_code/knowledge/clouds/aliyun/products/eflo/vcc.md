# 购买与配置灵骏连接（VCC）

产品入口：[智能计算灵骏（EFLO）](knowledge://clouds/aliyun/products/eflo/eflo.md)。本页说明 `ALIYUN::Eflo::Vcc` 的依赖、连接方式与计费边界；字段存疑时以官方 ROS 资源 schema 核对（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)），资源目录入口见 [ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)。

## 产品能力与依赖

`ALIYUN::Eflo::Vcc` 创建灵骏云上连接，把既有灵骏网段（VPD）接入 VPC，连通灵骏网络环境与阿里云网络环境（[CreateVcc](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-2022-05-30-createvcc)）。连接使用指定可用区（`ZoneId`）下的 vSwitch（`VSwitchId`）；VPD 必须预先存在，Vcc 不创建、不拥有该 VPD。`VpdId`、`VpcId`、`VSwitchId`、`ZoneId` 以及 `CENTR` 方式下的 CEN 实例均为已有资源或标识，由调用方参数提供或引用模板内已声明资源，Vcc 自身不创建这些前置资源。

## 连接方式：直连 VPC 还是经 CEN

- `ConnectionType` 必填，仅 `VPC`（直连 VPC）或 `CENTR`（经 CEN 连接）两个取值；枚举可能随版本变化，以官方 schema 为准。
- 直连 VPC 时灵骏连接与单个 VPC 直接连通；经 CEN 可与多个 VPC 连通。选择 CEN 方式会自动为相应 CEN 实例配置云服务，CEN 单独计费（[购买和管理灵骏连接](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-and-manage-lingjun-connections-1/)）。
- `CENTR` 时 `CenId` 条件必填（Length.Min=1），取已有 CEN 实例 ID；跨账号场景可配 `CenOwnerId`（CEN 实例所属账号 ID）；`VPC` 时不需要 `CenId`。
- 直连 VPC 需创建通往 VPC 的静态路由条目，灵骏连接才能访问 VPC；每个灵骏连接实例创建成功后自动创建 4 个边界路由器 VBR 实例，请勿修改其任何配置，否则可能导致灵骏连接失效（[购买和管理灵骏连接](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-and-manage-lingjun-connections-1/)）。
- 互联寻址：灵骏连接使用 `169.254.128.0/23` 作为互联设备的接口 IP 地址，该网段及子网 IP 地址无法通过灵骏连接互通，规划互联网络网段（`BgpCidr`）与排查连通性时注意（[购买和管理灵骏连接](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-and-manage-lingjun-connections-1/)）。

## 带宽与购买

- `Bandwidth`：整数，单位 Mbps，取值 1000–400000（即 1–400 Gbps，[CreateVcc](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-2022-05-30-createvcc)），对应 `Number` 类型参数。在 ROS 中变更带宽触发资源替换，本资源不编排升配订单，不要按普通可原地更新属性处理（[ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)）。
- 产品侧在控制台支持带宽范围内无级升降配：升配需先支付、降配立即退款，均按当前订单剩余天数结算；UpdateVcc API 可更新带宽峰值与名称（[购买和管理灵骏连接](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-and-manage-lingjun-connections-1/)、[UpdateVcc](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-2022-05-30-updatevcc)）。这些是产品/API 能力，不改变 ROS 资源按替换处理带宽变更的行为。
- 单流带宽限制：总带宽 ≤400 Gbps 时单流最大带宽为总带宽的 1/4；>400 Gbps 时单流最大可达 100 Gbps（[购买和管理灵骏连接](https://help.aliyun.com/zh/intelligent-computing-lingjun/create-and-manage-lingjun-connections-1/)）。
- 新购还是接管已购实例：省略输入属性 `VccId` 时，CreateVcc 自动下单并配置新连接；传入已购买、未配置的包年包月 VCC 实例 ID（Length.Min=1）时仅做配置（[CreateVcc](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-2022-05-30-createvcc)）。删除不退还已购订阅；完整退款语义以官方资源定义为准，可经 GetResourceType 核对。
- 输入 `VccId` 与输出 `VccId` 同名不同义：输入用于接管既有订阅实例；输出是创建/配置完成后返回的连接 ID。

## 创建前准备与易错边界

- 前置授权与异步创建：调用 CreateVcc 前须已通过 `InitializeVcc` 接口完成授权；创建为异步过程，接口返回连接 ID 时实例可能仍在创建中，状态 `Executing` 表示创建中、`Available` 表示创建成功，可经 `ListVccs` / `GetVcc` 查询进度（[CreateVcc](https://help.aliyun.com/zh/intelligent-computing-lingjun/api-eflo-2022-05-30-createvcc)）。
- 创建前由调用方备齐全部必填输入：`VccName`（连接名称）、`VpdId`（既有 VPD）、`VpcId`、`VSwitchId`、`ZoneId`、`BgpCidr`（互联网络的 CIDR 网段）、`Bandwidth`、`ConnectionType`；字符串属性均须非空（Length.Min=1），逐项以官方 schema 核对（[GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。
- 可选开关 `AccessCouldService`（是否启用云服务访问）：官方属性名即 `AccessCouldService`，不是 `AccessCloudService`，不要按直觉“纠正”拼写。
- 可选 `BgpAsn`（BGP 自治系统号，整数）与 `Tags`（创建时最多 20 个标签，列表项含 `Key`、`Value`）按需写入。
- `Description`（创建时赋予的描述）、`ResourceGroupId`（创建时分配的资源组）等可选属性按需填写，其余字段细节见官方 schema。

## 输出

- 唯一可用输出为 `VccId`，经 `Fn::GetAtt` 获取（[ListResourceTypes](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)）。
