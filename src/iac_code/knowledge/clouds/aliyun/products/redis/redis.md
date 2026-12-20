# 阿里云 Redis 选型指南

云数据库 Tair（兼容 Redis）是阿里云全托管、兼容 Redis 协议的数据库服务，提供亚毫秒级稳定时延，常用于缓存与应用加速；提供 Redis 开源版与 Tair（企业版）两种内核，即社区版与企业版。本页给出选型结论与导航，细节见各专题。[产品概述](https://help.aliyun.com/zh/redis/product-overview/what-is-apsaradb-for-redis)

## 相关知识

- [可用性查询](knowledge://clouds/aliyun/products/redis/availability.md)：部署或扩容前核对目标地域与可用区的规格库存与售卖限制。
- [申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)：`ALIYUN::REDIS::Connection` 的资源依赖、不可更新项、重复申请限制与变更路径。
- [审计日志配置迁移核对](knowledge://clouds/aliyun/products/redis/audit-log-migration.md)：`ALIYUN::REDIS::AuditLogConfig` 纳管审计保留天数的写入语义、地域共享约束与迁移前核对。
- [IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)：`ALIYUN::REDIS::Whitelist` 的资源依赖、更新边界、默认分组、`hidden` 分组排查与返回值。
- [分布式子实例查询条件与漏查排查](knowledge://clouds/aliyun/products/redis/instance-query.md)：`DATASOURCE::REDIS::Instances` 的筛选语义与子实例漏查排查。

## 资料查询顺序

- 已知 ROS 类型时先读「相关知识」专题；需要完整属性表或可运行示例时再打开官方 ROS 资源文档。
- 仍有缺口按单个资源类型查 ROS [`GetResourceType`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)（`ResourceType` 传 `DATASOURCE::REDIS::Instances`、`ALIYUN::REDIS::Whitelist`、`ALIYUN::REDIS::AuditLogConfig` 或 `ALIYUN::REDIS::Connection`）的当前 schema，不要拉取整份产品元数据，也不要凭记忆补约束或把截断摘录当完整枚举。
- 知识库与官方 schema 口径冲突时，以官方资源定义为准。

## 版本选择

新项目首选 Redis 7.0（最新，支持 Function）；已有项目沿用 Redis 6.0（多线程 IO，稳定）或 Redis 5.0（成熟稳定，兼容性要求高）。

## 产品系列

### 社区版（开源兼容）

| 架构 | 说明 | 适用场景 |
|------|------|----------|
| 标准版-单副本 | 单节点，无主备 | 开发/测试，低成本 |
| 标准版-双副本 | 主备架构，自动故障切换 | 生产环境基础选项 |
| 集群版 | 数据分片，水平扩展 | 大容量（> 64 GB）、高并发 |
| 读写分离版 | 主节点写，多只读节点 | 读多写少，扩展读能力 |

### 企业版

按访问延时、持久化需求与整体成本选择存储介质；性能与成本以 Redis 开源版为基准：

- 内存型（DRAM）：多线程高性能，支持多种 Tair 数据结构；性能约 300%、成本约 117%，适合游戏、视频直播等低延时高并发场景。
- 持久内存型（NVM）：每个操作持久化；性能约 90%、成本约 70%，适合交易快照、安全风控等兼顾持久化与成本的场景。
- 磁盘型（ESSD 云盘/SSD 盘）：性能约读 40%~60%、写 30%~40%，成本约 15%~20%，适合历史消息长期存储等大容量低成本场景。

依据[产品概述](https://help.aliyun.com/zh/redis/product-overview/what-is-apsaradb-for-redis)。

## 规格推荐

开发测试用 `redis.master.micro.default`（1 GB），小型应用用 `redis.master.small.default`（2 GB），中型应用用 `redis.master.mid.default`（8 GB），高并发用 `redis.master.large.default`（16 GB）；大容量需求选集群版并按分片数扩展（32 GB+）。

## 网络配置

- 生产环境：仅开放内网访问，禁止公网直连
- 安全 IP 白名单：限制为应用服务器网段；用模板纳管或调整来源网段时见下文「IP 白名单」
- SSL/TLS：敏感数据场景开启传输加密
- 确需公网（外部联调、数据迁移）时，用 `ALIYUN::REDIS::Connection` 为已有实例显式申请地址：创建实例不自带公网地址，该资源也不接管实例已有的公网地址。地址前缀、关联实例与连接类型必填且创建后不允许更新，仅服务端口可原地调整；改前缀、换实例或改连接类型须按[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)的变更路径规划，并同步收紧白名单。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)

## IP 白名单

`ALIYUN::REDIS::Whitelist` 为已有实例设置来源 IP 白名单，依赖已存在的实例，不创建实例；一个资源只管理一个分组，多个分组分别声明。实例 ID、分组名与分组属性创建后不可更新，只有 IP 列表可更新。未填分组名时作用于默认分组 `default`，属性为 `hidden` 的分组在控制台不显示。把既有分组纳入模板、调整来源网段或排查控制台看不到分组前，先按[IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)核对分组现状与变更路径。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)

## 持久化配置

生产环境建议 RDB + AOF 双持久化：RDB 定期全量快照，恢复快但可能少量丢失；AOF 近实时持久化，数据更安全但性能略低。

## 集群版选型

满足任一条件即考虑集群版：单实例内存 > 64 GB、QPS > 10 万、Key 数量 > 1 亿。注意事项：不支持跨 Slot 的多 Key 操作（MSET、Pipeline 需同 Slot）、SELECT 切换 DB（固定 DB 0），Lua 脚本需所有 Key 在同一 Slot。

## 读写分离版

适合读 QPS 远大于写 QPS 的场景（如新闻、商品详情）；只读节点 1-5 个，按读流量调整，主从同步有微秒级延迟，读业务需容忍。

## 最佳实践

- Key 命名规范：`{业务}:{模块}:{ID}`；设置合理 TTL，避免 Key 无限增长（内存打满）。
- 大 Value（> 10 KB）拆分或存 OSS，Redis 存引用。
- 禁止生产环境执行 `KEYS *`、`FLUSHALL` 等危险命令；监控内存使用率，超过 80% 及时扩容；慢查询阈值设为 10 ms。

## 审计日志配置迁移

`ALIYUN::REDIS::AuditLogConfig` 用于修改已有实例的审计日志设置，不创建实例，依赖一个已存在的实例。纳管是配置写入而非只读登记：创建或更新即按模板保留天数写入，不会沿用实例现值，且该值对当前地域全部 Redis 实例生效。纳管前先核对实例当前生效的保留天数与同地域其他实例的留存要求，确认一致或可接受后再写入；资源不含审计开关，纳管不等于开启审计。核对顺序、必填字段与更新边界、审计能力与成本影响见[审计日志配置迁移核对](knowledge://clouds/aliyun/products/redis/audit-log-migration.md)。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-auditlogconfig)

## 实例查询与子实例核对

`DATASOURCE::REDIS::Instances` 只读查询已有实例信息，不接管实例生命周期。核对分布式实例的子实例时显式传 `GlobalInstance=true`：`true` 只返回子实例，不是父子全量；`false` 仅表示不返回子实例，不能据此判断没有子实例，也不能承诺返回父实例。结果为空先核对筛选条件。详见[分布式子实例查询条件与漏查排查](knowledge://clouds/aliyun/products/redis/instance-query.md)。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-redis-instances)

## 库存与可用区

可用区（`ZoneId`）与实例规格（`InstanceClass`）受地域库存约束，上文推荐规格不保证在目标可用区长期可售。创建或扩容前先按[可用性查询](knowledge://clouds/aliyun/products/redis/availability.md)确认目标地域与可用区的售卖情况，再确定规格；首选规格不可用时按该专题的筛选口径在同类架构与介质中选择，不要写死后长期复用。
