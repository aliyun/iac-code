# 阿里云 Redis 选型指南

## 相关知识

- [可用性查询](knowledge://clouds/aliyun/products/redis/availability.md)

## 新购询价

- Redis 新购询价用 `DescribePrice`，`OrderType=BUY`。包年包月传 `ChargeType=PrePaid` 和月数 `Period`，省略计费方式默认按量。[接口文档](https://help.aliyun.com/zh/redis/developer-reference/api-r-kvstore-2015-01-01-describeprice-redis)
- Redis 双副本用 `NodeType=MASTER_SLAVE`。同规格的台数填 `Quantity`，`Instances` 用于传实例配置列表。
- Redis 包月报价取 `DescribePrice` 的订单原价 `Order.OriginalAmount` 或成交价 `Order.TradeAmount`，按 `Order.Currency`、数量和周期折算，不能把模块明细直接当作单台月价。
- 询价重试只修正报错字段，保留计费方式、周期、地域、规格和数量。若更改周期后订单金额不变，先核对计费方式并重询，未核实的费用单列，不计入合计。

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

## ROS 白名单授权方式

- `ALIYUN::REDIS::Instance.SecurityGroupId` 授权[指定安全组的成员](https://help.aliyun.com/zh/redis/user-guide/add-security-groups)。应引用客户端所属的安全组，组间入方向规则不会传递该授权。
- `ALIYUN::REDIS::Whitelist.SecurityIps` 用于按 IP 地址或网段授权。

## 公网连接计费

Tair（兼容 Redis）申请实例自带的[公网地址](https://help.aliyun.com/zh/redis/user-guide/apply-for-a-public-endpoint-for-an-apsaradb-for-redis-instance/)和通过该地址连接产生的公网流量暂不收费。实例费用和[额外购买的带宽](https://help.aliyun.com/zh/redis/product-overview/billable-items/)另计。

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
