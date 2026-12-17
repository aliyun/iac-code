# 创建 TSDB 实例

本文覆盖 `ALIYUN::TSDB::HiTSDBInstance` 的实例规格、网络、付费、访问控制、输出与更新决策。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 何时采用

- 需要独立创建 TSDB 实例并由 ROS 管理其生命周期时使用本资源；已有满足需求的实例时复用实例 ID。
- 首次建栈或需要环境隔离时，可在同一栈中创建 VPC 和交换机后引用其 ID；已有企业网络或需要固定部署位置时，由调用方传入 `VPCId`、`VSwitchId`、`ZoneId`。
- 复用既有网络或实例前，确认资源仍存在且属于目标账号与地域。

## 规格与容量

- `InstanceClass` 是实例规格字符串；`InstanceStorage` 是以 GB 为单位的整数容量，两者不能混淆。
- 官方资源文档列出的常见规格示例包括 `tsdb.1x.basic`、`tsdb.3x.basic`、`tsdb.4x.basic`、`tsdb.12x.standard`、`tsdb.24x.standard`、`tsdb.48x.large`、`tsdb.96x.large`。区域可售情况以当前资源 schema 与售卖信息为准，不要把该列表当作自行扩展的白名单。
- 官方资源文档按规格给出容量边界：基础版和标准版为 40–6000 GB，旗舰版为 320–32000 GB；ROS schema 的整体范围为 40–32000 GB。先确定规格，再选择容量，不要用整体范围替代按规格判断。

## 网络与可选配置

- 创建实例的必填输入为 `InstanceClass`、`InstanceStorage`、`VPCId`、`VSwitchId`、`ZoneId`。`VSwitchId` 指定的交换机必须属于 `VPCId` 指定的 VPC，`ZoneId` 需与实际部署可用区一致。
- `PayType` 可取 `POSTPAY`（按量付费）或 `PREPAY`（包年包月）。官方资源文档未给出可复用默认值；任务要求明确付费方式时显式写入。
- `PricingCycle` 与 `Duration` 仅在 `PayType: PREPAY` 时生效。`PricingCycle` 可取 `Month` 或 `Year`，默认 `Month`；`Duration` 默认 1，在 `Month` 下为 1–9，在 `Year` 下为 1–3。`PayType` 为 `POSTPAY` 或未设置时不要写入这两项。
- `DiskCategory` 官方文档列为 TSDB for InfluxDB 的磁盘类型，常见取值示例为 `cloud_efficiency`、`cloud_ssd`、`cloud_essd`；该语义不要推广到非 InfluxDB 场景。
- `SecurityIpList` 为访问白名单列表，元素可为单 IP 或 CIDR 网段字符串。官方示例包括 `127.0.0.1`、`192.168.0.1/24`；完整定义和业务开放范围以官方文档为准。
- `InstanceAlias` 仅是实例别名，便于人工识别，不能替代 `InstanceId` 参与依赖引用。

## 输出与更新

- 可用 `Fn::GetAtt` 返回 `InstanceId`、`EngineType`、`ConnectionString`、`PublicConnectionString`、`ReverseVpcIp`、`ReverseVpcPort`、`OrderId`。
- `EngineType` 是返回属性，不是选择引擎的输入属性；将实例用于 `ALIYUN::TSDB::InfluxDBUser` 前，先确认实例确实为 TSDB for InfluxDB。
- 官方资源表标记 `InstanceClass`、`InstanceStorage`、`VPCId`、`VSwitchId`、`ZoneId`、`PayType`、`PricingCycle`、`Duration`、`DiskCategory` 为不可更新，`InstanceAlias`、`SecurityIpList` 允许更新。变更不可更新字段前先确认官方替换语义，不要假定原地修改。
- 本页不验证规格库存、账号权限、部署可行性或运行时连通性。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
