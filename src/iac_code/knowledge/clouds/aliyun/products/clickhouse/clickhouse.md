# 云数据库ClickHouse

云数据库ClickHouse 是阿里云基于开源列式数据库 ClickHouse 的托管联机分析（OLAP）服务，内核完全兼容开源社区版本，分为企业版与社区兼容版；提供高数据压缩比、多核并行与向量化计算引擎，以及数据安全、集群动态扩容、监控运维等企业级能力，并与云上其他数据产品打通，用于构建云上海量数据分析平台。参见[什么是云数据库ClickHouse](https://help.aliyun.com/zh/clickhouse/product-overview/what-is-apsaradb-for-clickhouse)与[产品文档](https://help.aliyun.com/zh/clickhouse/)。

本页是 ROS 原生模板中使用 ClickHouse 资源的入口，覆盖两类已按官方 `GetResourceType` 摘要核对的资源：`DATASOURCE::ClickHouse::DBCluster`（查询已有集群）与 `ALIYUN::ClickHouse::SynDb`（RDS 到 ClickHouse 的库表同步）。集群创建等其他 ClickHouse 资源不在本页范围，使用前按 ROS 资源目录或 `GetResourceType` 确认；不据本页推断产品整体能力，也不据此删除模板中既有的非目标资源。

## 核心选型

- **读取已有集群详情**（连接地址、规格、引擎版本、计费与生命周期状态）：用 `DATASOURCE::ClickHouse::DBCluster` 只读查询。何时采用、刷新策略与输出用法见[查询已有 ClickHouse 集群](knowledge://clouds/aliyun/products/clickhouse/query-existing-cluster.md)。
- **把 RDS 数据同步进 ClickHouse**：用 `ALIYUN::ClickHouse::SynDb` 把已有 RDS 实例中的指定表同步到已有 ClickHouse 集群。必填配置、可选能力与接线方式见[将 RDS 数据同步到 ClickHouse](knowledge://clouds/aliyun/products/clickhouse/sync-rds-to-clickhouse.md)。
- **复用已有实例 vs 同栈创建**：复用已有实例时经参数 `Ref` 传入实例 ID；集群或 RDS 在同一模板中创建时，直接 `Ref` 创建资源即可，数据源查询不是必需步骤。只传递集群 ID 时，SynDb 的 `DbClusterId` 可直接 `Ref` 调用方参数；需要集群详情输出或任务要求先查询再同步时才引入数据源。
- 两个资源都不创建底层实例：数据源只查询、不修改集群，SynDb 只配置同步、不创建集群或 RDS 实例。

## 关键约束与操作判断

- 集群 ID 属性拼写不同且不可互换：SynDb 用 `DbClusterId`（小写 b），数据源用 `DBClusterId`（大写 B）；接线与对照见同步专题的易错边界。
- 同步任务硬约束：8 项必填属性、`SkipUnsupported` 须显式布尔值、`SynDbTables` 为列表且最多 10 项；逐项说明与超范围处理见同步专题。
- 本页未覆盖或摘录不完整的字段（如 `SynDbTables` 列表项结构、`SynDbs` 结构、`RefreshOptions` 默认值、数据源 `Ref` 返回值）：用 `aliyun_api` 调 ROS `GetResourceType`（`product="ros"`、`action="GetResourceType"`，指定 `ResourceType`）或官方资源 schema 确认；语义说明与官方示例用 `aliyun_doc_search`（ROS 传 `category_id=28850`）、`aliyun_api_doc` 或官方帮助文档。不凭字段名或 API/SDK 参数推断 ROS 层级，无法确认时如实说明，不填猜测值。
- `GetResourceType` 返回 “temporarily unavailable”、`aliyun_doc_search` 域名解析失败均属瞬时环境错误，不代表资源类型不受支持或文档不存在；回退离线官方摘要继续核对并如实报告。
- 网络与凭证可用时，可用 `aliyun_api` 调 ROS `ValidateTemplate`（`product="ros"`、`action="ValidateTemplate"`）校验模板；JSON 解析或校验通过不代表库存、权限、部署或运行时健康已验证。

## 相关页面

- 通用 ROS 模板写法：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数元数据规范：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 产品选型导航：[产品导航](knowledge://clouds/aliyun/products/index.md)
