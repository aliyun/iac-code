# 申请连接地址

## 何时申请

- 实例默认只提供专有网络地址。客户端在本地设备、跨地域等场景需要通过公网连接时，可申请公网连接地址；公网连接会降低实例安全性，不再使用时应及时释放。云原生版集群架构直连模式实例不支持申请公网地址。来源：[管理公网连接地址](https://help.aliyun.com/zh/redis/user-guide/apply-for-a-public-endpoint-for-an-apsaradb-for-redis-instance/)。
- 系统默认禁止所有 IP 访问。无论公网还是其他网络访问，都需先把客户端 IP、网段或 ECS 安全组加入白名单；敏感链路应评估 TLS 传输加密。来源：[设置 IP 白名单](https://help.aliyun.com/zh/redis/user-guide/configure-whitelists)、[开启 TLS 加密](https://help.aliyun.com/zh/redis/user-guide/enable-tls-encryption)。

## `ALIYUN::REDIS::Connection`

该资源用于为已有实例申请连接地址。完整定义见[Connection 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)。

- `InstanceId` 必须指向已存在的实例 ID。复用已有实例时由调用方提供；同栈创建实例时依赖实例资源并传入其 ID 或输出。
- `ConnectionType` 的官方取值为 `Public`、`Direct`。`Public` 用于公网连接地址；`Direct` 是集群实例直连地址，选择前先确认实例为集群实例。
- `Port` 是 Redis 服务端口，取值范围为 1024 到 65535 的整数。
- `ConnectionStringPrefix` 是连接地址前缀。官方文字摘录说明为 8–64 个字符、包含小写字母和数字；当前 schema 摘录给出 `^[a-z][a-z0-9-]{7,63}$`。两份官方摘录的长度和字符范围不一致时，以当前资源 schema 校验为准，不要把摘录推断成完整白名单。
- 成功创建后可用 `Fn::GetAtt` 读取 `ConnectionString`，作为客户端连接地址输出；它不是实例 ID。

## 复用已有实例与同栈创建

- **复用已有实例**：把 `InstanceId` 参数化，部署前核对实例 ID、状态、白名单、连接模式和安全要求。适合实例由其他流程创建、连接地址随应用栈发布的情况。
- **同栈创建**：实例资源需先完成创建并返回实例 ID，再由 `ALIYUN::REDIS::Connection` 引用；不要在实例未就绪时假设 ID 格式可推导。若同栈包含地址申请，需把网络变更纳入部署顺序和超时预算。

## 集群连接模式

- **代理模式**：请求经代理节点转发，提供负载均衡、读写分离、故障转移、代理查询缓存和长连接等能力，是官方推荐模式。来源：[Proxy 特性](https://help.aliyun.com/zh/redis/product-overview/features-of-proxy-nodes)。
- **直连模式**：绕过代理直接访问数据分片，更接近原生 Redis Cluster，可能降低代理转发耗时。主流客户端可能不支持 `SELECT`；涉及多 Key 的命令要求 Key 分布在同一 Slot，事务也要求所有 Key 在同一 Slot。来源：[Proxy 特性](https://help.aliyun.com/zh/redis/product-overview/features-of-proxy-nodes)、[命令限制](https://help.aliyun.com/zh/redis/developer-reference/limits-on-commands-supported-by-cluster-and-read-write-splitting-instances)。
- **代理模式差异**：支持 `SELECT`；`DEL`、`EXISTS` 等部分多 Key 命令可跨 Slot，但代理额外不支持 `WAIT`、`HELLO`、`CLIENT ID` 等命令。仍需按命令限制核对事务与客户端语义。来源：[命令限制](https://help.aliyun.com/zh/redis/developer-reference/limits-on-commands-supported-by-cluster-and-read-write-splitting-instances)。

## 易错边界

- 申请公网地址后实例状态会变为“网络变更中”，期间无法变配或重置密码；应安排在网络变更完成后再执行这些操作。来源：[管理公网连接地址](https://help.aliyun.com/zh/redis/user-guide/apply-for-a-public-endpoint-for-an-apsaradb-for-redis-instance/)。
- 直连模式下使用 Hash tag 可以让相关 Key 落在同一 Slot，但会放大分片热点；需与业务访问分布一起评估。
- 不要在同一实例上重复申请语义相同的地址；先核对已有连接地址、连接模式和端口，再申请新地址。

## 公网连接计费

Tair（兼容 Redis）申请实例自带的公网地址和通过该地址连接产生的公网流量暂不收费。实例费用和额外购买的带宽另计。

[公网地址](https://help.aliyun.com/zh/redis/user-guide/apply-for-a-public-endpoint-for-an-apsaradb-for-redis-instance/) · [额外购买的带宽](https://help.aliyun.com/zh/redis/product-overview/billable-items/)
