# 创建 Lindorm 实例：存储、引擎与计费

本专题覆盖 `ALIYUN::Lindorm::Instance` 的创建决策：何时创建、依赖什么、如何选择网络、存储、计费与治理，以及容易踩的边界。字段完整定义以 [官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-lindorm-instance#concept-022e1f1) 为准。

## 何时采用

- 需要在同栈新建 Lindorm 实例，并让后续资源或 `Outputs` 使用 `InstanceId`、`AuthInfos`、`JdbcUrlList` 时，声明本资源。
- 实例已存在或只需要实例 ID、详情时，不要重复创建，改用 `DATASOURCE::Lindorm::Instances`，见 [查询 Lindorm 实例：过滤条件与依赖](knowledge://clouds/aliyun/products/lindorm/query-lindorm-instances.md)。
- 需要按产品形态或引擎能力筛选实例时，在数据源侧完成；本资源只负责创建，不负责筛选或导入已有实例。

## 依赖与网络

- 官方 schema 必填属性为 `DiskCategory`、`InstanceName`、`VpcId`。`VpcId` 是实例所属 VPC 的 ID，`InstanceName` 是实例名称。
- `VSwitchId` 与 `ZoneId` 在 schema 中为可选，用于指定交换机与可用区落点；特定部署模式是否条件必填，以及它们与 `VpcId`、实例形态的匹配关系以官方资源文档为准。
- 复用已有 VPC、vSwitch 时直接传入已核实 ID；同栈创建网络资源时，通过 `VpcId` / `VSwitchId` 引用其输出，确保 Lindorm 实例创建发生在网络资源就绪之后。不要为了形成依赖而重复建网。
- `ResourceGroupId` 可选，用于资源组归属；是否填写由资源组治理要求决定。

## 存储与冷存储

- `DiskCategory` 必填，官方 schema 允许 `capacity_cloud_storage`、`cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`。摘录仅明确 `cloud_efficiency` 为标准型存储，其他取值的性能与容量语义以官方资源文档为准。
- `DiskCategory` 选择 `local_ssd_pro` 或 `local_hdd_pro` 时，官方描述关联 `CoreSpec` 节点规格；条件必填性与完整规格在摘录中被截断，采用本地盘前须核对官方资源文档，不要把其他存储类型的要求套用到本地盘。
- `ColdStorage` 为冷存储容量，范围 800–1000000；不指定则默认不开启冷存储。需要冷数据分层时显式配置，避免把“默认不启用”误当作已启用。
- `InstanceStorage` 为存储容量，单位 GB；官方摘要未给出完整取值范围，容量规划与上下限以官方资源文档为准。

## 引擎与节点

- 各引擎的节点数量、节点规格、范围和计费关联统一放在 [Lindorm 多模能力与引擎选型](knowledge://clouds/aliyun/products/lindorm/lindorm-capabilities.md)，本页不重复枚举。
- 创建前先确定业务启用的引擎组合，再按能力专题核对节点数量与规格；不要把规格示例当作完整枚举或校验白名单。
- 节点数量与规格按实际业务负载选择；本页不提供容量推导公式，未核实的取值不要写入模板。

## 计费与周期

- `InstanceChargeType` 为计费方式，官方描述的默认值为 `POSTPAY`（按量付费），语义值 `PREPAY` 表示包年包月；schema 还接受多种语义别名，完整列表以官方资源文档为准。
- 选择 `PREPAY` 时关联 `Period` 与 `PeriodUnit`。官方 schema 允许 `Period` 取 1、2、3、4、5、6、7、8、9、12、24、36，允许 `PeriodUnit` 取 `Month`、`Year` 及大小写变体；有效组合和条件必填性须以官方资源文档为准。
- 官方属性描述中出现的 `PayType` 未出现在本资源属性列表中；本 ROS 资源的计费属性名是 `InstanceChargeType`，不得凭 API、SDK 或控制台字段名推断 ROS 属性名与层级。

## 安全、治理与输出

- `SecurityIpList` 用于实例 IP 白名单；官方摘要未给出列表项结构，填写前须核对官方资源文档。
- `DeletionProtection` 为实例释放保护，默认 `false`；需要防止误释放时显式设置为 `true`。
- 可用输出属性（`Fn::GetAtt`）为 `InstanceId`、`AuthInfos`、`JdbcUrlList`。`InstanceId` 常用于同栈数据源查询、后续资源引用或栈输出；`AuthInfos` 与 `JdbcUrlList` 的内部结构未在离线摘要中给出，使用前须核对官方资源文档。

## 易错边界

- 仅填写业务需要、必填或条件必填的属性，不为了“补全配置”而主动写入服务默认值。
- 本地盘与 `CoreSpec`、包年包月与 `Period` / `PeriodUnit` 是最容易因条件缺失而失败的配置；官方资料不完整时先查询，不在正文推断。
- 可选能力的默认值不代表业务已经启用；冷存储、释放保护等能力需要按业务显式决策。
- 本页只覆盖模板设计与配置判断，不保证实例规格库存、账号权限、部署成功或运行时健康。
