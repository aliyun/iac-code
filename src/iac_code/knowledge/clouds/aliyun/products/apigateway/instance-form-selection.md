# 选择网关产品形态与专享实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

本页回答一个选型问题：什么时候适合用 `ALIYUN::ApiGateway::Instance` 创建或复用专享实例，业务目标为云原生 API 网关或 AI 网关时应依据什么判断、评估什么替代。字段约束与计费联动见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)，复用与刷新见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)，本页不重复。

## 产品形态与资源归属

- 官方产品正文：API 网关是 Higress 的企业版，分为云原生 API 网关与 AI 网关两个产品；前者深度整合 API 管理、流量网关与微服务网关能力，后者面向 AI 场景统一代理大模型 API 与 MCP Server（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。官方文档树同时保留原 API 网关（Traditional API Gateway）产品线，其实例类型为专享实例（VPC）与 Serverless 实例（[实例类型](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/instance-types)）。
- 官方 ROS 资源正文仅说明 `ALIYUN::ApiGateway::Instance` 用于创建专享实例，`InstanceSpec` 的完整规格指向“专享实例”文档，示例规格为 `api.s1.small`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）。
- 可核对的映射锚点是规格名：该“专享实例”文档位于原 API 网关产品目录，规格表含 `api.s1.small`、`api.s1.medium`、`api.s2.large`、`api.s2.large.x2`~`api.s2.large.x6` 共 8 种规格，与 ROS 示例规格命名一致（[专享实例](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/dedicated-instances)）；云原生 API 网关规格用 `apigw.*` 命名（如 `apigw.medium.x1`，[创建云原生API网关](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/user-guide/create-gateway)），AI 网关规格用 `aigw.*` 命名（如 `aigw.medium.x1`，[创建AI网关实例](https://help.aliyun.com/zh/api-gateway/ai-gateway/user-guide/create-a-gateway-instance)）。
- 依据上述文档目录归属与规格命名一致性可确认：这两个 ROS 类型操作的“专享实例”属于原 API 网关体系，**不是云原生 API 网关或 AI 网关的实例**，`DATASOURCE::ApiGateway::Instance` 查询的也是同一产品的实例。不要由“API 网关是 Higress 企业版”的产品定位推断本类型能创建那两类网关；“成功创建专享实例”不等于覆盖云原生 API 网关或 AI 网关场景。云原生 API 网关在 ROS 中对应 `APIG` 资源命名空间（如 `ALIYUN::APIG::Gateway`）。

## 「专享实例」是跨产品的商品类型词

云原生 API 网关与 AI 网关同样提供「专享实例（按量付费/包年包月）」商品类型（[云原生专享实例计费概述](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/billing-overview)、[创建AI网关实例](https://help.aliyun.com/zh/api-gateway/ai-gateway/user-guide/create-a-gateway-instance)），AI 网关另有 Serverless（按量付费）商品类型。同名不代表同产品：看到「专享实例」不等于 `ALIYUN::ApiGateway::Instance` 能覆盖目标场景，先按规格前缀（`api.*` / `apigw.*` / `aigw.*`）与文档所属产品线区分归属，再定资源类型。

## 按业务目标判断（可逐项检查）

逐条对照业务目标，命中即按对应产品选型，而不是默认创建专享实例：

- **统一代理大模型 API 或 MCP Server**（含 Agent 接入），需要多模型路由、负载均衡与 Fallback 机制、协议统一转换（OpenAI 兼容接口）、按消费者维度的 Token 限流与计量 → 选 AI 网关（[AI 网关概述](https://help.aliyun.com/zh/api-gateway/ai-gateway/product-overview/what-is-an-ai-gateway)）。专享实例不覆盖该场景；创建入口见[创建AI网关实例](https://help.aliyun.com/zh/api-gateway/ai-gateway/user-guide/create-a-gateway-instance)，其 ROS 支持是否覆盖 AI 形态未核实，本页不作断言。注意：原 API 网关支持把 PAI 上完成的模型、算法以普通 API 形态发布供业务系统调用（[原 API 网关产品概述](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/what-is-api-gateway)），这属于 API 托管，不等于 AI 网关的大模型统一代理与 MCP 治理；按是否需要统一代理与治理能力判断，不要仅因「模型接口要发布成 API」就互相替代。
- **融合流量网关与微服务网关**（与安全网关三合一），需要 K8s Ingress、服务发现、灰度发布等能力（支持 HTTP/REST/WebSocket API）→ 选云原生 API 网关（[云原生 API 网关概述](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway)）。专享实例不覆盖该场景；对应 ROS 类型为 `ALIYUN::APIG::Gateway`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-gateway)，正文说明“用于创建云原生API网关”），必填 `PaymentType`、`Spec`、`ZoneConfig`，返回 `GatewayId` 等；其属性体系与 `ALIYUN::ApiGateway::Instance` 不同，不要把 `InstanceSpec`、`ZoneId`、`ChargeType` 等字段照搬过去，使用前逐项核对该资源文档，本页不展开。也可在其控制台「实例 → 创建实例」购买页创建（[创建云原生API网关](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/user-guide/create-gateway)）。
- **传统 API 全生命周期托管**（发布、授权、流控、HTTPS 安全策略），典型场景如前后台分离架构、函数计算 Serverless 后端接入（[原 API 网关产品概述](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/what-is-api-gateway)），且沿用存量传统实例体系 → 才属专享实例的适用范围；受下节退市约束，新建已不是默认路径。创建并纳管用 `ALIYUN::ApiGateway::Instance`，字段决策见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **只读取存量实例配置**、出口地址、ACL 等，不接管生命周期 → 用 `DATASOURCE::ApiGateway::Instance`，见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。

## 可检查的回答（选型自检）

选用 `ALIYUN::ApiGateway::Instance` 前逐项回答，任一不满足即换产品评估，而不是换规格：

1. 业务能力需求是否落在原 API 网关的 API 托管/开放/管理定位内，而非大模型 API/MCP Server 统一代理或流量+微服务网关融合？
2. 拟用规格是否属于原 API 网关《专享实例》规格表（`api.s1.*`、`api.s2.*` 系列），而非 `apigw.*` / `aigw.*`？
3. 目标实例的产品归属是否与 `ApiGateway` 命名空间一致？复用查询同理：`DATASOURCE::ApiGateway::Instance` 只用于原 API 网关实例，不要用它的查询结果判断云原生 API 网关/AI 网关实例的存在或配置。

## 退市时间线：新建与续费的硬约束

官方退市公告说明：原 API 网关与 MSE 云原生网关的能力统一合并至云原生 API 网关，并对两者启动退市（[原 API 网关退市公告](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/)）。时间线为（UTC+08）：

- **2026年8月23日：停止新购**，不再支持实例的新购（已生效）。因此用 `ALIYUN::ApiGateway::Instance` 新建专享实例不是默认推荐路径：新建场景先评估云原生 API 网关；确需传统专享实例时，先经官方渠道确认目标地域是否仍受理，不要假设 ROS 类型存在即可成功新建。
- **2027年3月21日：包年包月实例停止续费**；按量付费实例不受影响，包年包月实例可转换为按量付费后继续使用。选 `PrePaid` 时必须评估该续费截止点，字段联动见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- **2027年9月21日：全面停止服务**，控制台、支持服务和工单服务同步下线。官方建议在全面停服前将业务迁移至云原生 API 网关。

存量实例在停服前仍可查询、管理，复用决策见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。

## 专享实例的容量与计费条件（存量场景）

以下条件已按官方文档核实，可逐项对照（[实例类型](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/instance-types)、[专享实例](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/dedicated-instances)）：

- **独享资源与固定 IP**：专享实例提供独享的公网/内网入口与出口 IP、独立隔离的服务器集群；Serverless 实例多租共享、IP 不固定。需要固定入口/出口 IP（如对外白名单）时只有专享形态满足。
- **容量与 SLA**：按规格提供 99.95%~99.99% SLA，最大 RPS 2500~60000；请求 Body 上限 32MB（Serverless 为 8MB），支持 IPv6 入口/出口（Serverless 不支持）。完整规格表见专享实例文档，`api.s1.*`/`api.s2.*` 是常见示例而非可售穷尽清单。
- **计费构成**：费用 = 实例规格费（按量或包年包月）+ 公网出访流量费，不按 API 调用次数计费；Serverless 为调用次数 + 流量计费。持续稳定高流量下按规格付费更可预期。
- **Serverless 实例**由原共享实例升级而来，同属传统体系，同样受上述停止新购约束；`ALIYUN::ApiGateway::Instance` 只创建专享实例，不覆盖 Serverless 形态，不要把本类型属性套用到 Serverless 创建。

## 复用前如何确认既有实例形态

复用栈外实例前，用 `DATASOURCE::ApiGateway::Instance` 查询并读取 `InstanceType`、`InstanceSpec`（及 `InstanceSpecAttributes`）输出，对照官方专享实例规格表确认形态与容量；输出归属与刷新取舍见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。该数据源与实例资源对应同一实例体系，不要假设它能查询云原生 API 网关或 AI 网关的实例。

## 地域与易错边界

- 把“专享实例”当成云原生 API 网关或 AI 网关的实例形态是最常见选型错误：类型名含 ApiGateway 不代表覆盖 API 网关产品线的全部能力。选错产品形态的代价是能力缺口而非字段报错：模板可以合法创建传统专享实例，但大模型统一代理、MCP Server 代理、K8s Ingress 融合等目标不会因此实现；选型评审先对照本页条件，再进入[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)的字段核对。
- 忽视退市公告，把新建专享实例当作默认选型，或选包年包月而不评估 2027年3月21日的续费截止点。
- 混用规格体系：专享实例规格为 `api.s1.*` 等，云原生 API 网关与 AI 网关另有实例规格，两套命名不通用，不要互相套用。
- 专享实例存在地域支持差异：官方[实例类型](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/instance-types)页列出暂不支持专享实例的地域（常见示例如 cn-heyuan，清单会变化）；受支持可用区须经 `DescribeZones` 查询，部署前以官方文档与查询结果为准。
- 本页只确认产品形态归属、选型方向与退市时间线，不断言未核实的部署能力（如专享实例对具体微服务协议的支持、AI 形态能否由某 ROS 类型创建），不宣称库存、权限、部署或运行时健康已验证；配额与使用限制以官方[使用限制](https://help.aliyun.com/zh/api-gateway/traditional-api-gateway/product-overview/limits)与购买页为准，未覆盖字段按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)处置。
