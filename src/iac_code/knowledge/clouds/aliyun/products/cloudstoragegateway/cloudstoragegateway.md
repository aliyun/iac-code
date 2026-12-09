# 云存储网关（Cloud Storage Gateway）

云存储网关（CSG）是可部署在用户本地数据中心和阿里云上的软网关，以对象存储 OSS 为后端存储，为云上和云下应用提供标准 NFS/SMB 文件服务与 iSCSI 块存储，让应用像操作本地文件夹和磁盘一样使用 OSS 资源（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)、[产品主页](https://help.aliyun.com/zh/csg/)）。

本页覆盖 ROS 资源 `ALIYUN::CloudStorageGateway::Gateway`（创建网关）与数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`（查询已有网关集群，只读），用于编写与复核原生 ROS 模板；网关集群的新建与列表查询、网关日志投递见对应专题。

## 核心选型

- **部署位置**：`Location` 取 `Cloud`（云上）或 `On_Premise`（本地数据中心），逐字一致；位置决定规格、网络与带宽字段的适用性，判断见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。
- **服务类型**：`Type` 取 `File`（文件网关）或 `Iscsi`（块网关），逐字一致。
- **网关集群来源**：复用已有集群用数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`（调用方提供已知集群 ID）；同栈新建集群用创建资源 `ALIYUN::CloudStorageGateway::StorageBundle`；筛选集群列表用 `DATASOURCE::CloudStorageGateway::StorageBundles`。三者是不同资源类型，输入与输出清单不得混用，字段约束与引用见[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)。
- **日志投递**：为既有网关启用日志用创建资源 `ALIYUN::CloudStorageGateway::GatewayLogging`（不创建网关，日志目标为日志服务 SLS 的 project/logstore 名称），见[为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md)。

## 关键约束

- Gateway 必填属性：`Category`、`Location`、`Name`、`Type`（均 string）。`Category` 官方默认 `Cloud`，但仍必填，须显式写入或引用参数。
- Gateway 的 `StorageBundleId` 在 schema 中标记可选，实为**条件必填**：未指定 `ResourceRegionId` 时必须指定。
- 数据源的 `StorageBundleId` 恒必填；数据源只读、不创建集群，目标集群须已存在，是否真实存在只能在部署时确认。
- 枚举逐字一致：`On_Premise`（下划线）、`Iscsi`（大小写）、单数数据源 `RefreshOptions` 的 `Always`/`Never`。
- 生成范围：只写用户要求、必填与条件必填的属性，不主动补写可选默认值；用户指定的逻辑 ID、取值列表与属性清单逐字保留，用户明确指定的模式或规格即使等于默认值也显式写入；用户明确限定清单时逐项落实、不擅自增删，也不删除既有非目标资源。
- 用户要求参数全部由调用方提供时，参数定义不写 `Default`（ROS 参数的必填性由此表达），不添加 `Required` 等未经官方 schema 或通用参数规范确认的键。
- 离线核对只证明 JSON 语法、引用与 schema 约束；库存、权限、部署与运行时健康未经部署验证，不得宣称已验证。

## 资源指引与专题

- Gateway 的位置驱动配置、命名、计费与带宽、集群依赖、最短片段与易错点：[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)；官方 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway
- 数据源输入输出、刷新策略、复用/新建/列表选型、依赖编排与条件控制：[查询与复用网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-reuse.md)；官方 schema：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle
- 网关日志的必填输入、SLS 前置条件与返回值边界：[为既有网关启用日志](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-logging.md)；官方 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging

## 查询顺序与重试

1. 先读本页、专题与随任务提供的离线官方摘要，直接取用已核实的字段与约束，不重复搜索已确认内容。
2. 字段未覆盖、说明截断或版本存疑时查官方 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；环境只提供文档工具时改用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")`；文档搜索用 `aliyun_doc_search`（ROS 传 `category_id=28850`），摘要不够时再用 `web_fetch` 获取完整官方文档。
3. 元数据查询或文档搜索遇到「临时不可用」、网络/DNS 错误时，短暂等待后至多重试同一调用一次；仍失败则报告临时故障，优先使用离线已核实来源并显式标注未确认项，不臆造取值，也不据此判定 API 或资源类型不受支持。
4. 参数元数据：本产品离线摘要未给出这些资源的产品级 `AssociationProperty` 取值，不得臆造；通用参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。通用规范要求该元数据而取值经查询（含一次重试）仍无法确认时，省略 `AssociationProperty`，保留 `Label` 与 `ParameterGroups`，并在交付说明中注明未确认；省略该控制台元数据不影响语法与引用结构的离线检查。
5. 环境未提供 `aliyun_api`/`ros_stack` 在线工具时无法执行 `ValidateTemplate`：完成离线核对（必填齐全、枚举/范围/长度、条件必填依赖、`Ref`/`Fn::GetAtt` 目标合法、`Condition` 已声明），并在交付说明中注明未做在线校验。
