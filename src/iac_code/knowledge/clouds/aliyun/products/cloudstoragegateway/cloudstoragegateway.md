# 云存储网关（Cloud Storage Gateway）

云存储网关（CSG）是可在阿里云上或用户本地数据中心部署的软网关，以对象存储 OSS 为后端存储，向云上和云下应用提供标准 NFS/SMB 文件服务和 iSCSI 块存储服务，让应用像操作本地文件夹和磁盘一样使用 OSS 资源（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)、[产品文档首页](https://help.aliyun.com/zh/csg/)）。适合想把 OSS 接入现有文件/块存储工作流、又不想改造应用协议的场景。

## ROS 资源与核心选型

本产品编排涉及两类 ROS 资源，先按业务问题做选择，再查对应专题：

- **创建网关**：`ALIYUN::CloudStorageGateway::Gateway`，创建成功后经 `Fn::GetAtt` 取 `GatewayId`。部署位置（云上/本地）、服务类型（文件/块）、计费、网络接入等决策见[网关部署选型与配置](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)）；文件网关规格在创建时按负载条件选定（`GatewayClass` 可选、不允许更新），负载条件对照与性能不达标时的排查顺序见该专题「按负载条件选规格与性能排查」一节。
- **复用已有网关集群**：`DATASOURCE::CloudStorageGateway::StorageBundle` 只读查询已存在的集群（StorageBundle），不创建资源；Gateway 加入哪个集群、集群 ID 由参数直供还是同栈查询，见[复用已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)（[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)）。

| 业务问题 | 决策要点 |
| --- | --- |
| 网关部署在哪 | `Location` 取 `Cloud`（云上）或 `On_Premise`（本地数据中心）；本地网关可忽略规格与交换机等云上字段 |
| 提供什么服务 | `Type` 取 `File`（NFS/SMB 文件网关）或 `Iscsi`（iSCSI 块网关），按应用访问协议选择 |
| 加入哪个集群 | 复用已有集群时给 `StorageBundleId`；不提供 `ResourceRegionId` 时 `StorageBundleId` 为条件必填 |
| 怎么计费 | `PostPaid` 默认 `false`（包年包月），`true` 为按量付费；属可选项，按需显式设置 |

## 关键约束

- Gateway 必填属性为 `Category`、`Location`、`Name`、`Type`。`Category` 文档虽给默认值 `Cloud`，仍属必填，须显式写入或引用参数，不得省略。
- 枚举逐字一致：`Location` 为 `Cloud`/`On_Premise`（注意下划线），`Type` 为 `File`/`Iscsi`（注意大小写）。`Category` 的完整允许取值官方摘要未枚举，以[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway) 为准，不得臆造。
- 云上与本地字段适用性不同：`GatewayClass`、`VSwitchId`、`PublicNetworkBandwidth` 面向云网关；本地（数据中心）网关可忽略或不适用于这些字段。
- 数据源的 `StorageBundleId` 是恒必填输入；Gateway 的同名属性是条件必填，两处规则不同，详见专题。

## 易错边界

- 类型名 `ALIYUN::CloudStorageGateway::Gateway` 中的 `Gateway` 是类型短名，不是资源逻辑 ID：逻辑 ID、`Fn::GetAtt` 目标与按其派生的参数名均以调用方明确命名为准，核对方法见[网关部署选型与配置](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)「易错边界」。
- 模板 JSON 可解析不等于可部署：必填/条件必填、枚举拼写、集群与交换机是否真实存在，都要在部署前逐项核对；数据源目标集群是否存在只能在部署时确认。调用方限定字段范围时，还须双向核对键集，确认没有少写必填项、也没有多写未要求的描述或其他可选键，三层描述的区分见[网关部署选型与配置](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)「命名与描述」。
- 官方摘要中被截断的字段（`Name` 完整命名规则、`GatewayClass` 云上取值、`VSwitchId` 网络位置约束、`ReleaseAfterExpiration` 的 `false` 语义、`RefreshOptions` 的 `Always` 语义等）在上文对应专题中标注了查询入口，启用前查官方 schema/文档确认，不据摘录推断完整约束。
- `Fn::GetAtt` 只能取官方输出清单中的属性：Gateway 仅 `GatewayId`；数据源为 `CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。
- 通用 ROS 模板参数元数据写法（`AssociationProperty`、`Label` 等）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；本产品官方摘要未给出产品级关联取值，不得编造。
