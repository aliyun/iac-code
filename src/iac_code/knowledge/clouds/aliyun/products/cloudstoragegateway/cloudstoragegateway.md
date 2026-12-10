# 云存储网关（CSG）

云存储网关（Cloud Storage Gateway，CSG）是可部署在本地数据中心和阿里云上的软网关：以对象存储 OSS 为后端存储，为云上和云下应用提供业界标准的 NFS/SMB 文件服务与 iSCSI 块存储，让应用像操作本地文件夹和磁盘一样使用 OSS（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)、[产品主页](https://help.aliyun.com/zh/csg/)）。

ROS 侧对应一个创建资源和两个只读数据源：创建网关用 `ALIYUN::CloudStorageGateway::Gateway`；查询已有网关集群（StorageBundle）用 `DATASOURCE::CloudStorageGateway::StorageBundle`（单集群）或 `DATASOURCE::CloudStorageGateway::StorageBundles`（集群列表）。数据源只查询、不创建集群；目标集群是否真实存在只能在部署时确认。

## 核心选型：盘点已有集群，还是新建网关

- 只盘点或核对已有集群：仅声明数据源，不创建 Gateway。已有集群 ID 用单数类型；要拿地域内集群集合用复数类型。输入输出差异与刷新策略见[查询已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-lookup.md)。
- 需要新建网关提供 OSS 访问：声明 Gateway。先定部署位置 `Location`（`Cloud` 云上 / `On_Premise` 本地）与网关类型 `Type`（`File` 文件网关，NFS/SMB / `Iscsi` 块网关，iSCSI，按应用访问协议选择），这两个选择决定计费、网络与规格字段的适用性。部署取舍与计费语义见[规划云上与本地网关部署](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。
- 集群来源：网关必须归属网关集群。复用已有集群由参数直供集群 ID 或用单数数据源查询；同栈新建集群用创建类资源 `ALIYUN::CloudStorageGateway::StorageBundle`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)），数据源不创建集群。
- 同栈「先查后建」：让 Gateway 的 `StorageBundleId` 通过 `Fn::GetAtt` 引用单数数据源的 `StorageBundleId` 输出，形成隐式依赖（先查询、后创建）；集群 ID 也可由调用方参数经 `Ref` 直接传入。

## 资源用途与关键约束

### ALIYUN::CloudStorageGateway::Gateway

创建云上或本地网关（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)）。`Properties` 下 `Category`、`Location`、`Name`、`Type` 为必填字符串；`Category` 官方描述给出默认值 `Cloud`，但仍属必填，应显式写入。关键条件约束：未指定 `ResourceRegionId` 时必须指定 `StorageBundleId`，即网关必须落到已有集群或明确地域。创建后 `Fn::GetAtt` 仅可取 `GatewayId`。计费、网络、规格与命名的配置判断见[规划云上与本地网关部署](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。

### DATASOURCE::CloudStorageGateway::StorageBundle

按已知 ID 查询单个已有网关集群，只读、不创建资源，目标集群须已存在（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)）。必填输入 `Properties.StorageBundleId`；输出 `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`，可供 Gateway 引用或写入模板输出。输入输出层级、刷新策略与同栈依赖写法见[查询已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-lookup.md)。

### DATASOURCE::CloudStorageGateway::StorageBundles

查询指定地域的网关集群列表，适合盘点已有集群，无需预先知道集群 ID（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)）。无必填输入，仅可选 `RefreshOptions`，可用空 `Properties` 查询；输出 `StorageBundleIds`（ID 列表）、`StorageBundles`（详情列表）。选型、元素字段与引用边界见[查询已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-lookup.md)。

## 易错边界

- 单数 `StorageBundle` 与复数 `StorageBundles` 是不同资源类型，输入输出清单不可互换（`StorageBundleId` ≠ `StorageBundleIds`）；列表输出不能整体赋给 Gateway 的单值 `StorageBundleId`，详见集群查询专题。
- 枚举逐字一致：`On_Premise`（下划线）、`Iscsi`（大小写）、`Always`/`Never`。
- 部分字段说明在官方摘录中未完整收录，启用前用 ROS `GetResourceType` 或对应官方资源文档确认完整定义，不从摘录推断缺失取值；各专题列出待查证项。

## 通用写法边界

`Ref`/`Fn::GetAtt` 合法目标、参数元数据（`AssociationProperty` 等）、条件与输出的通用规则见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)与 ROS 官方文档，本页不重复。本产品官方资料未给出已确认的产品级 `AssociationProperty` 取值，不得为凑齐元数据而臆造。本页只支撑模板编写与离线核对；云端库存、权限与部署结果以实际部署为准。
