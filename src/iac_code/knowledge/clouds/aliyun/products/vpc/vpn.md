# VPN 与私网访问

SSL-VPN 用于个人终端接入 VPC；IPsec-VPN 用于公司网络、数据中心与 VPC 的站点互联。已有 VPN、专线或云企业网连接满足要求时可以复用，是否新增接入取决于现有网络条件。

## 安全组来源

入方向 `SourceCidrIp` 匹配到达 ECS 的源地址，目标 VPC 的 `CidrBlock` 表示云内地址空间，不能用于推断外部访问来源。

| 接入方式 | 应放行的来源 |
| --- | --- |
| 公司网络经私网路由接入，保留源地址 | 公司侧实际源网段 |
| SSL-VPN 客户端接入 | SSL 服务端分配的客户端地址池，非客户端原有本地网段 |
| 经过代理或 SNAT | ECS 实际看到的代理或转换后源地址 |

新建 VPN 客户端地址池可以按网络规划选择；复用已有接入时，从现有配置确定实际来源，无法确定再向用户确认。不要把新建 VPC 的推荐网段代替已有外部来源。

## 连通条件

私网访问需要接入、双向路由和安全组放行共同满足；ROS 模板校验或 Preview 不验证实际网络连通性。SSL-VPN 客户端地址池应避免与本端 VPC、客户端本地网段重叠。

[VPN 接入方式](https://help.aliyun.com/zh/vpn/product-overview/what-is-vpn-gateway) · [SSL-VPN 配置与访问检查](https://help.aliyun.com/zh/vpn/sub-product-ssl-vpn/getting-started/connect-a-client-to-a-vpc) · [安全组规则](https://help.aliyun.com/zh/ecs/user-guide/security-group-rules)
