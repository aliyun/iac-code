# DDoS 防护

阿里云 DDoS 防护针对 DDoS（分布式拒绝服务）攻击提供流量检测与清洗，保障攻击持续期间业务仍可访问（[产品文档](https://help.aliyun.com/zh/anti-ddos/)）。两条产品主线：**DDoS 原生防护**旁路部署、无需改变网络架构即可直接提升云产品公网 IP 的防御能力；**DDoS 高防（Anti-DDoS Pro / Anti-DDoS Premium）**把业务流量经高防实例清洗后按端口转发规则回源。本页是涉及 `ALIYUN::DDoSPro::Port` 与 `ALIYUN::DDoS::Policy` 的 ROS 原生模板产品入口；字段约束按官方资源文档与 ROS `GetResourceType` schema 核对，摘录中被截断的语义以官方页面为准。

导航：[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 核心选型

- **快速加固已有云上资产（ECS、EIP、SLB 等）→ 原生防护**：无需改变网络架构或更换 IP，绑定 IP 后分钟级生效，主要防御三层、四层流量型攻击。策略生效方式影响防护预期：标准型云产品的防护策略（黑白名单、区域封禁等）仅在遭受攻击且流量被清洗时生效；增强型云产品（目前特指高防 EIP）的策略始终生效，所有流量均经清洗中心处理，可提供 Tbps 级全力防护。见[什么是 DDoS 原生防护](https://help.aliyun.com/zh/anti-ddos/anti-ddos-origin/what-is-anti-ddos-origin)。
- **版本与地域边界**：原生防护 1.0 企业版与 2.0 后付费企业版已停止新购；2.0 包年包月中小企业普惠版仅防护当前账号下一个地域的标准型资产（不支持高防 EIP），企业版覆盖账号下所有地域的标准型资产与高防 EIP。来源同上。
- **业务需要经高防实例代理转发回源 → 高防实例 + 端口转发规则**：用 `ALIYUN::DDoSPro::Port` 声明转发规则，防护策略对象用 `ALIYUN::DDoS::Policy`。
- **复用既有实例 vs 同栈创建**：Port 不创建高防实例，`InstanceId` 必须指向已存在的实例（由参数传入，或 `Ref` 引用模板中已声明的实例资源）；高防实例的 ROS 资源类型未在已核实资料中覆盖，同栈创建实例前先查 ROS `GetResourceType` 元数据，不得虚构其属性。

## ALIYUN::DDoSPro::Port：高防端口转发规则

在既有高防实例上声明一条端口转发规则，把指定前端协议/端口的流量转发到源站 IP 列表。依赖与影响选择的条件：

- 依赖既有高防实例（`InstanceId`，必填，string）；接入前确认业务协议在 `FrontendProtocol`（必填，string）仅有的 `tcp`/`udp` 两种取值内；`RealServers`（必填，list）为源站 IP 列表，一次最多 20 项，超出时先规划拆分或收敛源站。
- `FrontendPort`（转发端口）/`BackendPort`（源站端口）可选，schema 类型是 string 而非数值，取值 0–65535，必须按字符串写入；已核实 `Fn::GetAtt` 输出仅 `FrontendPort`，需要其他输出先查官方 schema。
- **迁移结论：官方属性表中五个属性的「允许更新」均为否，任何属性调整都只能替换（删旧建新），不能原地更新。**需要纳管现网规则、改动属性取值或决定保留还是直接替换时，读[迁移高防端口转发规则与保护既有资源](knowledge://clouds/aliyun/products/ddos/port-migration.md)；只改写引用或参数接线、属性取值不变的模板调整不必展开该专题。
- 传参与组合细节见[配置端口转发规则与防护策略](knowledge://clouds/aliyun/products/ddos/ddos-resource-config.md)；完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port)。

## ALIYUN::DDoS::Policy：防护策略

声明一条防护策略，按 `Type` 区分策略类型，维护黑名单、白名单与策略配置内容。依赖与影响选择的条件：

- 必填 `PolicyName`、`Type`（均 string）；`Type` 取值 `default`（默认防护策略）、`l3`（IP 防护策略）、`l4`（已核实摘录被截断，完整语义见官方文档，不得臆断）。
- 黑/白名单（`BlackIpList`/`WhiteIpList`，list）各最多 1999 项，批量封禁或放行前先评估容量；可选能力仅在场景要求时写入，不主动补齐默认值。
- `ActionType` 与 `Content` 的取值写法有易错边界（类型与枚举不一致、map 子结构未核实），填写前先读[配置专题](knowledge://clouds/aliyun/products/ddos/ddos-resource-config.md)。
- 已核实 `Fn::GetAtt` 输出：`Content`、`PolicyId`、`PolicyName`、`Type`。完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy)。

## 资源关系与依赖

- 在已核实属性范围内，Port 与 Policy 之间没有属性级互引字段（Port 不接收策略 ID，Policy 不接收端口或实例绑定字段），二者是场景级组合：端口接入负责转发，防护策略负责防护配置。不得虚构跨资源的 `Ref`/`Fn::GetAtt` 依赖。
- 组合依赖用通用 ROS 机制表达：`Ref` 共享已声明参数，确有创建顺序要求时用 `DependsOn`；若策略需关联具体实例或端口，先查官方 schema 确认承载字段（如 `Content` 子字段），不得凭字段名或 API/SDK 参数推断 ROS 层级与引用关系。

## 查询入口

已核实资料仅覆盖上述字段；未核实与截断事项清单见[配置专题](knowledge://clouds/aliyun/products/ddos/ddos-resource-config.md)。使用前查 ROS `GetResourceType` 元数据或上文链接的官方资源文档，仍无法确认时如实说明，不得编造取值。部署结果、库存配额、权限与运行时健康不在离线校验范围内。
