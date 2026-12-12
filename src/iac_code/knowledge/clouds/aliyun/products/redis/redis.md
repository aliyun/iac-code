# 阿里云 Redis 选型指南

云数据库 Tair（兼容 Redis）是阿里云全托管、兼容 Redis 协议的数据库服务，提供亚毫秒级稳定时延，常用于缓存与应用加速；提供 Redis 开源版与 Tair（企业版）两种内核，分别对应下文「产品系列」中的社区版与企业版。本页给出选型结论与操作导航，配置细节见各专题。[产品概述](https://help.aliyun.com/zh/redis/product-overview/what-is-apsaradb-for-redis)

## 相关知识

- [可用性查询](knowledge://clouds/aliyun/products/redis/availability.md)
- [申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)：`ALIYUN::REDIS::Connection` 为已有实例申请公网连接地址，创建实例不自带公网地址。地址前缀、关联实例与连接类型必填且创建后不允许更新，仅服务端口可原地调整；改前缀、换实例或改连接类型无法靠普通更新栈原地完成，须按专题的变更路径规划（新建地址资源或显式启用替换更新）。仅在确需公网（如外部联调、数据迁移）时申请并收紧白名单；取值约束与生效条件见专题。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)

## 版本选择

| 版本 | 说明 | 推荐 |
|------|------|------|
| Redis 7.0 | 最新，Function 支持，性能提升 | 新项目首选 |
| Redis 6.0 | 多线程 IO，稳定 | 已有项目 |
| Redis 5.0 | 成熟稳定 | 兼容性要求高 |

## 产品系列

### 社区版（开源兼容）

| 架构 | 说明 | 适用场景 |
|------|------|----------|
| 标准版-单副本 | 单节点，无主备 | 开发/测试，低成本 |
| 标准版-双副本 | 主备架构，自动故障切换 | 生产环境基础选项 |
| 集群版 | 数据分片，水平扩展 | 大容量（> 64 GB）、高并发 |
| 读写分离版 | 主节点写，多只读节点 | 读多写少，扩展读能力 |

### 企业版

- 持久内存型：内存 + 持久化，比标准版成本低 40%
- 存储型：海量数据，冷热数据混合

## 规格推荐

| 场景 | 推荐规格 | 内存 |
|------|----------|------|
| 开发/测试 | redis.master.micro.default | 1 GB |
| 小型应用（Session/缓存） | redis.master.small.default | 2 GB |
| 中型应用 | redis.master.mid.default | 8 GB |
| 高并发应用 | redis.master.large.default | 16 GB |
| 大容量需求 | 集群版，按分片数扩展 | 32 GB+ |

## 网络配置

- 生产环境：仅开放内网访问，禁止公网直连
- 安全 IP 白名单：限制为应用服务器网段
- SSL/TLS：敏感数据场景开启传输加密

## 持久化配置

- RDB（快照）：定期全量快照，恢复快，数据可能有少量丢失
- AOF（追加日志）：近实时持久化，数据更安全，性能略低
- 推荐：生产环境开启 RDB + AOF 双持久化

## 集群版选型

适用条件（满足任一即考虑集群版）：
- 单实例内存需求 > 64 GB
- QPS 超过 10 万
- Key 数量超过 1 亿

集群版注意事项：
- 不支持跨 Slot 的多 Key 操作（MSET、Pipeline 需同 Slot）
- 不支持 SELECT 切换 DB（固定 DB 0）
- Lua 脚本需确保所有 Key 在同一 Slot

## 读写分离版

- 适合读 QPS 远大于写 QPS 的场景（如新闻、商品详情）
- 只读节点数量：1-5 个，按读流量动态调整
- 主节点和只读节点数据同步有微秒级延迟，读业务需容忍

## 最佳实践

- Key 命名规范：`{业务}:{模块}:{ID}`，如 `user:session:12345`
- 设置合理 TTL，避免 Key 无限增长（内存打满）
- 大 Value（> 10 KB）拆分或存 OSS，Redis 存引用
- 禁止生产环境执行 `KEYS *`、`FLUSHALL` 等危险命令
- 监控内存使用率，超过 80% 及时扩容
- 慢查询阈值设为 10 ms，定期分析优化

## 审计日志保留时间

`ALIYUN::REDIS::AuditLogConfig` 必填 `Properties.InstanceId`（实例 ID）和 `Properties.Retention`（审计日志保留天数，1–365 的整数）。参数化时分别使用 `String` 和 `Number`。使用 `Fn::GetAtt` 的 `InstanceId` 读取该配置关联的实例 ID。

官方 ROS 文档说明，`Retention` 对当前地域的所有 Redis 实例生效。修改前应按地域核对其他实例的保留要求。 [AuditLogConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-auditlogconfig)

## 库存相关属性（模板中须参数化为 Parameters）

| 属性 | 说明 |
|------|------|
| ZoneId | 可用区 |
| InstanceClass | 实例规格 |
