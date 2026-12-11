# 云数据库 Memcache 版产品参考

云数据库 Memcache 版（ApsaraDB for Memcache）是基于内存的 Key-Value 缓存服务，支持海量小数据高速访问，用于缓解后端存储压力、提升网站或应用响应速度；兼容 Memcached 协议的客户端可直接与服务通信（[产品指南](https://help.aliyun.com/zh/memcache/)）。本入口面向 `ALIYUN::Memcache::Instance` 与 `ALIYUN::Memcache::Whitelist` 的 ROS 模板设计、复核与配置判断，不覆盖控制台图形化操作和运行期监控排障。

## 核心选型

- **新建缓存实例**：需要新的托管缓存层时，同栈声明 `ALIYUN::Memcache::Instance`，先确定规格/容量、网络、付费与访问配置，详见[创建实例并选择规格与网络](knowledge://clouds/aliyun/products/memcache/create-instance.md)。
- **复用已有实例**：既有实例已满足缓存需求、本次只调整来源 IP 时，不要重建实例；只维护白名单并绑定既有实例 ID，详见[配置实例 IP 白名单](knowledge://clouds/aliyun/products/memcache/configure-whitelist.md)。
- **网络与付费**：`NetworkType` 常见取值为 `CLASSIC`、`VPC`，默认 `CLASSIC`；`ChargeType` 默认 `PostPaid`。VPC 组网、包年包月、自动续费与可选配置的取舍放入实例专题。
- **访问控制**：用 `ALIYUN::Memcache::Whitelist` 按目标实例控制来源 IP；同栈创建与复用已有实例时，`InstanceId` 的取值路径不同，具体见白名单专题。
- **连接与依赖**：客户端连接使用实例输出的 `ConnectionDomain` 与 `Port`；配套资源依赖和跨资源引用使用 `InstanceId`。

## 资源导航

| ROS 资源类型 | 用途 | 操作专题 | 可用 `Fn::GetAtt` 输出 |
| --- | --- | --- | --- |
| `ALIYUN::Memcache::Instance` | 创建并配置云数据库 Memcache 版实例 | [创建实例并选择规格与网络](knowledge://clouds/aliyun/products/memcache/create-instance.md) | `ConnectionDomain`、`InstanceId`、`InstanceName`、`Port`、`QPS` |
| `ALIYUN::Memcache::Whitelist` | 为指定实例配置 IP 白名单分组 | [配置实例 IP 白名单](knowledge://clouds/aliyun/products/memcache/configure-whitelist.md) | `SecurityIpGroupAttribute`、`SecurityIpGroupName`、`SecurityIps` |

`Fn::GetAtt` 只能使用上表官方清单中的输出属性；不要把 API 返回字段或控制台展示字段类推为 ROS 输出。

## 操作判断

- 同栈创建实例时，白名单等配套资源应引用实例资源的 `InstanceId` 输出，由 ROS 依据引用建立“先实例、后白名单”的依赖；复用已有实例时，由调用方提供实例 ID，本栈只维护配套资源，避免为同一用途重复创建实例。
- 官方摘录截断的字段不作为完整校验规则；使用 `Password`、`BackupPolicy`、VPC 联动或白名单默认分组前，先核对[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539)或 ROS `GetResourceType`，仍无法确认时保持未确认。
- 本入口只支持模板设计与离线配置判断，不宣称库存、权限、费用、部署或实例运行健康已验证。

## 相关导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [产品导航](knowledge://clouds/aliyun/products/index.md)

## 官方来源

- 云数据库 Memcache 版产品指南：https://help.aliyun.com/zh/memcache/
- `ALIYUN::Memcache::Instance` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539
- `ALIYUN::Memcache::Whitelist` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-whitelist#concept-2473472
