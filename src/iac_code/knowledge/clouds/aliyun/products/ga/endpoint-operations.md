# 配置 GA 终端节点与访问安全

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

## 何时配置单个或批量终端节点组

标准型智能路由中，单个终端节点组查询 `ALIYUN::GA::EndpointGroup`；同一监听需要一次配置多个终端节点组时，可使用 `ALIYUN::GA::EndpointGroups`。基础型和自定义路由分别按各自资源链选型，不能用批量智能路由资源替代。

批量资源的关键判断如下，完整定义见 [EndpointGroups 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)：

- `Properties.AcceleratorId` 和 `Properties.ListenerId` 均为必填字符串且不可更新，分别指向目标实例及其所属监听；二者必须属于同一条实际转发链路。
- `Properties.EndpointGroupConfigurations` 为必填列表，支持 1–10 项，可整体引用求值为列表的 `Json` 参数。每项必填 `EndpointGroupRegion`。
- `EndpointGroupConfigurations[].EndpointConfigurations` 是可选项。一旦配置，每项必填 `Type`、`Endpoint` 和整数 `Weight`（0–255）。`SubAddress` 按当前 Schema 和具体端点类型使用。端点类型、权重范围及端点值以目标环境的当前 Schema 与可用性查询为准，不把常见示例当作完整枚举或校验白名单。
- 使用 `Fn::GetAtt` 读取 `EndpointGroupIds`，获得本批创建的终端节点组 ID 列表，不要当作单个组 ID。

## 地域与源站依赖

- 标准型 EIP 加速地域写在 `IpSets.AccelerateRegion[].AccelerateRegionId`，不是 `IpSets.Properties` 顶层属性；基础型从 `BasicIpSet` 当前 Schema 查询 `AccelerateRegionId`。
- `EndpointGroupRegion` 与源站实际地域一致。加速地域根据客户端分布选择，不能用源站地域代替客户端接入判断。
- 源站 ID、IP、域名及 HTTPS 证书 ID 由用户提供或从真实 API 结果选择。复用已有源站时同时核对地域、VPC/VSwitch 和公网/私网连接类型。
- 监听协议、端口、IP 版本和带宽建议参数化。业务已明确时，可按调用方要求设置有依据的默认值和 `AllowedValues`，不将资源枚举自动复制到参数层。详见[参数字段与取值限制](knowledge://clouds/aliyun/products/ga/resource-schema.md)。地域和线路是否可用通过[运行时查询专题](knowledge://clouds/aliyun/products/ga/availability.md)核验。

## 健康检查与高可用

健康检查、终端节点权重和终端节点组流量比例仅用于**标准型智能路由**：

- 生产环境应开启健康检查；HTTP(S) 使用专用健康路径，TCP 使用 TCP 探测，具体参数根据源站约束和当前 Schema 设置。
- 权重和健康检查不能代替应用容灾。需结合多终端节点、多地域及源站自身高可用设计。
- 基础型和自定义路由不套用上述健康检查或权重属性，应使用业务探测或独立监控设计容灾。

## 客户端源 IP 与访问边界

- HTTP/HTTPS 通过 `X-Forwarded-For` 获取真实客户端 IP，后端必须正确解析代理链。
- TCP 仅在后端支持时启用 Proxy Protocol 或 Schema 返回的源 IP 保留能力，否则可能导致协议解析失败。IPv6 客户端访问 IPv4 源站时，UDP 不保证保留 IPv6 源 IP。[保持客户端源 IP](https://help.aliyun.com/zh/ga/user-guide/preserve-client-ip-addresses)
- 监听只开放业务所需端口；固定客户端使用 ACL 白名单，先确认策略组条目与[空组行为](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。HTTPS 证书作为外部输入，不能把 GA 当作证书签发或应用鉴权服务。
- 涉及中国内地 Web 服务时检查 ICP 备案；涉及跨境网络时依据用户资质和当前可用线路生成，不猜测资质。
