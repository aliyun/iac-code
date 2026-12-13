# 选型与架构决策

## 何时采用

- **Redis 开源版**：以开源 Redis 兼容性、常规缓存和开源生态适配为主。常见售卖版本示例包括 Redis 开源版 4.0–7.0、Tair 企业版 5.0–10.0；具体能力仍需按当前售卖版本和命令兼容性核对，不能只用版本号推断能力。
- **Tair（企业版）**：从访问时延、持久化需求、数据结构、存储介质和整体成本选择形态。内存型适合性能优先和扩展数据结构；磁盘型适合大容量、温冷数据和成本优先场景；持久内存型停止新购后，新部署应评估官方仍在售卖的替代形态。
- **Tair Serverless KV**：分布式集群架构，支持自动扩缩容和按实际用量计费，适合流量峰谷明显、希望降低弹性运维复杂度的业务。
- **读写分离**：读写比高、热点读明显、读性能需要扩展时优先评估，同时确认业务能接受复制延迟。

来源：[产品概述](https://help.aliyun.com/zh/redis/product-overview/what-is-apsaradb-for-redis)、[选型参考](https://help.aliyun.com/zh/redis/product-overview/select-an-apsaradb-for-redis-instance)、[停止新购公告](https://help.aliyun.com/zh/redis/product-overview/notice-new-purchases-of-tair-enterprise-edition-persistent-memory-instances-are-now-unavailable)、[开启读写分离](https://help.aliyun.com/zh/redis/user-guide/enable-read-write-splitting)。

## 架构判断

| 架构 | 何时采用 | 判断与边界 |
| --- | --- | --- |
| 标准（主备） | 常规缓存、中小规模、运维复杂度低的业务 | 主备实时同步与自动切换提供高可用形态；单副本无数据热备，仅适合测试或纯缓存 |
| 集群 | 数据量、连接数、吞吐或容量需要分片扩展 | 需同时选择分片规格和分片数；连接模式会影响命令能力 |
| 读写分离 | 读远大于写、热点读明显 | 需为云原生、高可用、1 GB 及以上；集群实例需使用代理模式 |
| Serverless KV | 流量峰谷明显、希望自动伸缩 | 能力、售卖范围和配额以当前产品文档为准 |

读写分离的只读节点数量不是固定 1–5：常见范围为标准架构 1–9 个、集群架构每分片 1–4 个；实际可购数量以当前售卖和配额为准。所有只读节点均从主节点同步，业务需容忍复制延迟。来源：[开启读写分离](https://help.aliyun.com/zh/redis/user-guide/enable-read-write-splitting)。

## 规格与容量

1. 先按业务预估容量、带宽、连接数和 QPS 选择实例类型、架构、规格与购买量；官方建议安全规格（预估量 ÷ 购买量）小于 80%。
2. 集群总容量较大而单分片容量较小时，大 Key 更容易耗尽所在分片；应结合 Key 设计评估分片规格。
3. 官方对集群总容量与单分片规格给出常见建议：总容量 16–64 GB 时单分片 2 GB 及以上，64–256 GB 时 4 GB 及以上，大于 256 GB 时 8 GB 及以上。这是设计参考，不是切换架构的硬性阈值。
4. 持久化 Fork 写时复制、白名单、审计、大 Key、热 Key 等增强功能内存开销由阿里云承担，不占用购买规格容量。

来源：[选型参考](https://help.aliyun.com/zh/redis/product-overview/select-an-apsaradb-for-redis-instance)。目标地域库存与可用区查询见[可用性查询](knowledge://clouds/aliyun/products/redis/availability.md)。

## 运行与数据设计

- 按业务用途组织 Key，并为有时效的数据设置 TTL。发现大 Value 或热 Key 时，检查访问分布，按业务拆分数据或把不必常驻缓存的内容放到对象存储。
- 避免在生产流量中执行全量阻塞扫描或危险清库命令。监控内存、热点和慢查询，按实际负载调整规格、分片和告警阈值。
- 按业务恢复目标选择[持久化与恢复方案](knowledge://clouds/aliyun/products/redis/persistence-and-recovery.md)。需要追踪命令操作时查阅[审计日志配置](knowledge://clouds/aliyun/products/redis/audit-log-retention.md)。

## 易错边界

- 不要把“内存超过某个固定 GB 数、QPS 达到某个固定值”当作切换集群的唯一条件；应综合容量、带宽、连接数、QPS、成本和可用规格。
- 读写分离不是所有架构都可开启；经典实例需先转换为云原生，集群实例需使用代理模式。
- 单副本实例没有数据热备，不能按主备高可用实例设计故障恢复目标。
- 代理模式与直连模式的命令能力不同；选择直连模式后需评估多 Key 命令、事务和客户端兼容性，详见[申请连接地址](knowledge://clouds/aliyun/products/redis/connection-address.md)。
