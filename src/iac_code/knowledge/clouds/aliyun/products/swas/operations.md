# 资源边界与运维操作

相关选型与产品入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。本页汇总影响日常运维与费用判断的产品边界；选型结论见入口。

## 套餐、数据盘与公网 IP

- 套餐已包含系统盘、公网带宽和流量能力，不要为同一能力重复配置 ECS 系统盘或 EIP。
- 每台实例最多挂载一块单独计费的数据盘；存储不足时扩容该盘或升级套餐，不能新增第二块。数据盘与实例绑定，不能卸载，到期时间相同，续费需一起处理。创建实例时已同时购买数据盘的，后续只能扩容这块盘；数据盘不能合并到系统分区，需要更大系统盘时升级套餐。
- 实例创建后默认配置一个固定公网 IP，该 IP 不能更改，到期释放后不保留；「默认一个」是默认分配口径，不代表产品只支持单个公网 IP，需要多个公网 IP 时按[套餐类型与公网 IP 选型](knowledge://clouds/aliyun/products/swas/plan-selection.md)先核实再决策。

## 网络互通

- 同账号同地域的实例默认内网互通；访问 VPC 内的 ECS 或数据库等其他云产品需先建立 VPC 连接。

## 防火墙

- 实例使用 SWAS 防火墙控制入方向流量，出方向默认允许，不套用 ECS 安全组。
- 默认放行端口随操作系统不同：Linux 为 TCP 22、80、443；Windows 为 TCP 3389、80、443；ICMP 默认放行。
- 最多可创建 50 条规则；25 端口默认禁用，发邮件优先使用 465。按最小授权原则配置业务端口与来源地址。
- 公网访问异常先按[实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)核对 `DdosStatus`/`BusinessStatus`，再查防火墙端口与规则。

## 计费口径

- 套餐和数据盘按包年包月购买，适用的超额公网流量按量计费。套餐可能为固定流量配额或流量不限，判断以当前套餐与计费说明为准，不凭峰值带宽推断流量无限。

## 升级影响

- 仅支持以套餐为单位升配，不支持降配，也不支持单独升级 CPU、内存、系统盘或带宽。
- 不支持跨实例规格族或跨云盘类型升级：官方升配限制列出通用型、CPU 优化型、多公网 IP 型、国际型、容量型、上一代六类规格族，它们之间不能相互升级；云盘类型不能跨类型升级（官方以上一代套餐举例：SSD 云盘不能升级为 ESSD 云盘）。升级涉及系统盘扩容时，升级后还需扩容分区及文件系统才生效。
- 升级套餐会引起重启，公网/私网 IP、操作系统、防火墙、快照、自定义镜像和到期时间保持不变。

## 备份与重置

- 重要数据保留备份；重置系统前备份系统盘数据，重置会清除原有系统盘内容。快照创建免费，但数量与保留策略受产品限制，不能导出。

资源限制见[使用限制](https://help.aliyun.com/zh/simple-application-server/product-overview/limits)，数据盘操作见[挂载数据盘](https://help.aliyun.com/zh/simple-application-server/user-guide/attach-a-data-disk)，防火墙规则见[管理防火墙](https://help.aliyun.com/zh/simple-application-server/user-guide/manage-the-firewall-of-a-server)，计费口径见[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)，升级限制见[升级套餐配置](https://help.aliyun.com/zh/simple-application-server/user-guide/upgrade-a-simple-application-server)。
