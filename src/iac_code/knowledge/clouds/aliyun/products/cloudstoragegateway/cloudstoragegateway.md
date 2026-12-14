# 云存储网关（Cloud Storage Gateway）

云存储网关（CSG）是可部署在用户本地数据中心和阿里云上的软网关，以对象存储 OSS 为后端存储，为云上和云下应用提供标准 NFS/SMB 文件服务与 iSCSI 块存储服务，让应用像操作本地文件夹和磁盘一样使用 OSS 资源（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)、[产品文档首页](https://help.aliyun.com/zh/csg/)）。适合把 OSS 接入现有文件/块存储工作流、又不想改造应用访问协议的场景。本页是产品入口，只保留核心选型与关键判断；字段约束、编排细节与核验步骤按需读取同目录专题。

## 核心选型

| 业务问题 | 关键判断 | 专题 |
| --- | --- | --- |
| 网关部署在哪 | `Location` 取 `Cloud`（云上，随 VPC 网络部署）或 `On_Premise`（本地数据中心）；位置决定规格、交换机、公网带宽等云上专用字段的适用性 | [网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md) |
| 提供什么服务 | `Type` 取 `File`（NFS/SMB 文件网关）或 `Iscsi`（iSCSI 块网关），按应用现有访问协议选择 | [网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md) |
| 集群从哪来 | 网关须归属网关集群（StorageBundle）：复用已有集群用单数数据源查询或由调用方直供集群 ID；无可复用集群或业务需独立集群时同栈新建；盘点筛选用列表数据源。三者是不同资源类型，输入输出不得混用；未提供 `ResourceRegionId` 时 `StorageBundleId` 为条件必填 | [查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md) |
| 集群怎么划分 | 文件备份、数据分发、容灾、多机房快速发布等需要云上与线下（或多站点）网关间数据流动的场景，相关网关共用同一集群：同栈只新建一个集群、各网关引用其集群 ID 输出，或复用同一已有集群；相互独立的业务各自建集群。混合部署位置、跨地域共用集群等约束未确认，部署前按专题清单查证 | [查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md) |
| 怎么计费 | `PostPaid` 在按量付费与包年包月之间取舍，属可选项；默认值与到期释放行为（`ReleaseAfterExpiration`）是另一项可选决策，见网关专题 | [网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md) |
| 要不要投递日志 | 为既有网关启用日志用 `GatewayLogging`，不创建网关；日志目标是日志服务 SLS 的 project/logstore 名称，网关与 SLS 资源须已存在 | [为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md) |

## 资源用途与依赖

- `ALIYUN::CloudStorageGateway::Gateway`（创建网关）：创建以 OSS 为后端的网关实例，成功输出 `GatewayId`。先定部署位置与服务类型，再按位置取舍规格与网络字段；集群归属有前置条件（未指定 `ResourceRegionId` 时必须提供 `StorageBundleId`）。必填明细、枚举拼写、计费默认值与云上网络要求见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)，字段依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)。
- `ALIYUN::CloudStorageGateway::StorageBundle`（同栈新建集群）：无可复用集群或业务需独立集群时先创建（互通场景多台网关共用同一新建集群），最小创建仅需合规的集群名称（`StorageBundleName` 必填，没有 `StorageBundleId` 输入）；输出 `StorageBundleId` 供一台或多台网关共享引用，形成先建集群、后建网关的依赖。字段约束见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)，字段依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)。
- `DATASOURCE::CloudStorageGateway::StorageBundle`（查询已有集群）：只读查询、不创建资源；调用方提供已知集群 ID（`StorageBundleId` 恒必填，与 Gateway 同名属性为条件必填不同），目标集群须已存在，存在性只能在部署时确认。输入输出与刷新策略见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)，字段依据[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)。
- `DATASOURCE::CloudStorageGateway::StorageBundles`（集群列表查询）：盘点或筛选已有集群，无必填输入，输出集群 ID 列表与信息列表；列表输出不能整体传给网关的单值 `StorageBundleId`。取舍见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)，字段依据[官方列表数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)。
- `ALIYUN::CloudStorageGateway::GatewayLogging`（启用网关日志）：为既有网关启用日志投递，目标为日志服务 SLS 的 project/logstore 名称；不创建网关，网关与 SLS 目标须已存在，且本资源无 `Fn::GetAtt` 输出。前置条件与引用边界见[为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md)，字段依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging)。

## 关键边界

- 离线核对通过不等于可部署：必填/条件必填、枚举拼写、集群与交换机是否真实存在、权限与库存都要在部署前逐项确认；数据源目标集群的存在性只能在部署时确认。
- 官方摘要中被截断的字段（完整命名规则、规格枚举、网络位置约束、释放与刷新语义等）在对应专题标注了查询入口，启用前查官方 schema/文档确认，不臆造取值。
- 参数必填性只由不写 `Default` 表达；调用方要求「必填参数」不是补写 `"Required": true` 的理由，该键仅在调用方逐字指定时写入；调用方限定「仅使用要求的字段」时，`Description`、`Label` 等官方合法但未指定的元数据键也不自行补写，口径与依据见[模板核验与元数据查询](knowledge://clouds/aliyun/products/cloudstoragegateway/schema-verification.md)。
- 专题已完整核实的字段直接取用，不做在线二次确认；仅截断、未覆盖或冲突的字段才查证，重试一次仍失败即转离线来源。字段查证顺序与重试、工具回退、参数元数据降级、调用方命名与逻辑 ID 识别、`Default`/`Required` 口径和 `ValidateTemplate` 不可用时的离线清单，统一见[模板核验与元数据查询](knowledge://clouds/aliyun/products/cloudstoragegateway/schema-verification.md)；通用 ROS 参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
