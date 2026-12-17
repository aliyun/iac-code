# 可用性查询

相关入口：[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)。

## 查询可用 Redis 规格

查询入口可使用 `aliyun_api(product="r-kvstore", action="DescribeAvailableResource", params={"InstanceChargeType":"PostPaid","Engine":"Redis"})`；`InstanceChargeType` 也可传 `PrePaid`（包年包月）。查询结果应与目标产品类型、架构、部署模式、版本和地域可用区一起核对。

## 筛选判断

1. 从返回结果中确认可用的实例规格、可用区和售卖限制。
2. 按[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)中的规格推荐与架构选型，结合容量、带宽、连接数、QPS 和成本判断候选规格。
3. 首选规格不可用时，在同类架构和介质中选择满足性能与容量要求的最接近可用规格，并复核分片数、连接模式和命令兼容性。
4. 涉及经典版、云原生版或集群直连模式时，额外核对连接模式和公网地址能力是否满足业务网络边界。

可用性结果只回答“当前地域能否部署”，不替代实例类型、架构、版本兼容性判断和业务压测。相关依据见[官方产品概述](https://help.aliyun.com/zh/redis/product-overview/what-is-apsaradb-for-redis)。
