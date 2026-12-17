# DDoS 防护

## 产品用途

阿里云 DDoS 防护用于抵御 DDoS 攻击，产品形态覆盖云产品自身的基础防御，以及经 Anti-DDoS Pro / Anti-DDoS Premium 实例接入的四层转发防护。本入口覆盖的 ROS 资源主要是 `ALIYUN::DDoSPro::Port` 与 `ALIYUN::DDoS::Policy`，分别用于高防实例上的端口转发规则与防护策略，不负责购买或创建防护实例。本文用于产品选型、模板设计与配置排查，不代表库存、配额、权限、部署成功或运行时健康已验证。选型时先确认是否需要改变网络架构、业务暴露面与防护层级（[DDoS 防护产品总览](https://help.aliyun.com/zh/anti-ddos/)）。

## 核心选型

- **不改网络架构、提升云产品基础防御**：优先评估 DDoS 原生防护。该产品购买实例并绑定 IP 后分钟级生效，主要防御三层、四层流量型 DDoS 攻击（[什么是 DDoS 原生防护](https://help.aliyun.com/zh/anti-ddos/anti-ddos-origin/what-is-anti-ddos-origin)）。本入口未核实其 ROS 实例资源，模板创建或绑定前先查官方资源定义。
- **经高防实例做四层端口转发**：使用 `ALIYUN::DDoSPro::Port`。该资源只声明转发规则，不创建实例；实例 ID、前端协议和源站列表是必要输入。字段级判断见[端口转发规则接入](knowledge://clouds/aliyun/products/ddos/port-forwarding.md)。
- **维护防护策略**：使用 `ALIYUN::DDoS::Policy`。该资源负责策略名称、黑白名单与策略内容，不承担端口转发，也不在已核实字段内与 Port 互相传递 ID。字段级判断见[防护策略维护](knowledge://clouds/aliyun/products/ddos/policy-management.md)。
- **业务暴露面、合规要求或成本不确定**：先从 DDoS 防护产品总览确认方案，再选择资源；不要仅凭资源名推断防护能力。
- **字段冲突、取值不全或资料临时不可用**：先查官方资源定义与产品文档，再把未确认项保持为未知。操作顺序见[资料核对与临时失败处理](knowledge://clouds/aliyun/products/ddos/lookup-and-retry.md)。

## 关键约束与操作判断

- `ALIYUN::DDoSPro::Port` 依赖既有实例 ID。复用已有实例时，实例 ID 通常经参数传入；若要同栈创建实例，必须先核实官方实例资源类型、属性与输出，不能让 Port 资源承担实例创建。
- `ALIYUN::DDoSPro::Port` 只覆盖 `tcp`、`udp` 四层转发，不适用于 HTTP/HTTPS 等七层接入。
- `ALIYUN::DDoS::Policy` 与 `ALIYUN::DDoSPro::Port` 可以按业务场景同栈组合，但已核实字段中没有属性级互引；不要为了“看起来相关”而添加 `Ref`、`Fn::GetAtt` 或 `DependsOn`。
- 具体字段取值、长度、嵌套结构和更新行为以对应官方资源定义为准；本文摘录只作为已核实事实，不作为完整枚举或校验白名单。

## 官方依据

- DDoS 防护产品总览：<https://help.aliyun.com/zh/anti-ddos/>
- 什么是 DDoS 原生防护：<https://help.aliyun.com/zh/anti-ddos/anti-ddos-origin/what-is-anti-ddos-origin>
- `ALIYUN::DDoSPro::Port` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port>
- `ALIYUN::DDoS::Policy` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy>
