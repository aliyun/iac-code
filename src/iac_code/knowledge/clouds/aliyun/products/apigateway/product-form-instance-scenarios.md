# 区分产品形态与实例适用场景

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

需求已经指向统一代理大模型 API 与 MCP Server 的 AI 场景，或要把 API 管理、流量网关与微服务网关能力整合时，先读本页确认产品形态和 ROS 实例指引的边界，再决定是否使用 `ALIYUN::ApiGateway::Instance` 或 `DATASOURCE::ApiGateway::Instance`。本页只做产品形态与适用场景决策；实例属性、创建输入、查询输出与模板写法见入口链接的对应专题。

## 官方能力定位

[产品指南](https://help.aliyun.com/zh/api-gateway/)说明阿里云 API 网关是 Higress 的企业版，并划分为两个产品：

- **云原生 API 网关**：将 API 管理、流量网关与微服务网关能力深度整合，定位为高性能、高扩展性的网关；业务目标是以网关整合 API 管理、流量与微服务能力时，先按该产品定位核对交付方式。
- **AI 网关**：面向 AI 场景全新打造，统一代理大模型 API 与 MCP Server，并提供集成与治理能力；业务目标是代理或治理大模型 API、MCP Server 时，先按该产品定位核对交付方式。

这两个名称是产品能力定位，不是 ROS 资源类型，也不是资源逻辑 ID。方案中不要把产品名改写成 `ALIYUN::ApiGateway::CloudNativeGateway`、`ALIYUN::ApiGateway::AIGateway` 这类未在本目录出现的类型；资源类型仍须逐字使用官方定义。

## 本目录实例指引的适用边界

- [实例资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)说明 `ALIYUN::ApiGateway::Instance` 用于创建并管理专享网关实例；是否采用、必填属性与更新边界见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)与[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。
- [数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)说明 `DATASOURCE::ApiGateway::Instance` 只按必填 `InstanceId` 查询单个已有实例，输出覆盖规格、计费、网络与访问控制等只读信息；绑定与刷新边界见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- `ALIYUN::ApiGateway::Signature` 只处理后端签名，`ALIYUN::ApiGateway::VpcAccessConfig` 只处理专有网络后端授权；它们不能替代产品形态选择，也不能证明 AI 网关或云原生 API 网关能力已交付。

关键边界：本目录上述指引覆盖的是专享网关实例的创建与只读查询，不是两类产品的完整能力清单。现有官方摘录未建立「专享网关实例」这一实例形态与云原生 API 网关、AI 网关两个产品的对应关系；不能从「创建了专享实例」推出「已交付云原生 API 网关或 AI 网关能力」，不能把 `InstanceType`、`InstanceSpec` 或数据源输出当作产品形态映射证据，也不得反向从产品名推断应使用的 ROS 类型。未核实不等于官方判定不存在对应关系；需要给出确定结论时先查官方产品文档。

## 决策顺序

1. **按能力定位识别需求**：需求强调大模型 API、MCP Server 统一代理与治理时，先按 AI 网关定位确认；需求强调 API 管理、流量网关与微服务网关整合时，先按云原生 API 网关定位确认。两类能力同时出现时逐项确认交付路径，不默认一个实例或一个资源覆盖全部。
2. **先确认官方交付路径**：在[产品指南](https://help.aliyun.com/zh/api-gateway/)及对应产品文档中确认该产品应通过何种控制台、API 或 ROS 资源交付，以及是否需要专享网关实例。官方路径未确认前，把资源选择标记为待核实，不用「新建实例」填补空白。
3. **路径确认后再选资源**：官方路径确认需要创建专享网关实例时，用 `ALIYUN::ApiGateway::Instance`；确认只需读取已有实例信息时，用 `DATASOURCE::ApiGateway::Instance`。创建后要按实际返回与只读查询核对现状，不以模板写入作为产品能力已生效的证据。
4. **回到资源专题核对约束**：创建四项必填、计费周期、更新边界、数据源刷新与输出归属分别在[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)、[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)与[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)处理，本页不重复属性细节。

方案落笔前自查三点：能力对照是否来自官方产品指南；是否说明本目录实例指引面向专享网关实例；是否显式提示实例形态与两类产品的对应关系未在现有摘录中核实，并给出官方查询入口。

## 易错边界

- 把 `ALIYUN::ApiGateway::Instance` 的资源名或「专享实例」直接当成云原生 API 网关、AI 网关的产品交付证明；资源创建成功只说明专享网关实例已创建，不说明对应能力已按业务目标启用、配置并验证。
- 把 `DATASOURCE::ApiGateway::Instance` 的规格、计费、ACL 等查询输出当成产品能力或交付路径已经确认的证据；数据源只读，不创建、不修改资源，查询结果不证明产品能力已交付，也不证明该实例就是某类产品形态的交付对象。
- 把后端签名或 VPC 授权配置当成 AI 场景、微服务网关整合场景的产品选型依据；产品形态判断只服务于实例资源与数据源的选择，不用于推断 `ALIYUN::ApiGateway::Signature` 或 `ALIYUN::ApiGateway::VpcAccessConfig` 的能力范围。
- 把官方摘录未说明对应关系解释成「确定无对应」「确定互斥」或「确定互相覆盖」；未核实只要求先查官方产品文档，不支持替代结论，也不是拒绝使用实例资源的理由。
- 为 AI 或微服务网关场景直接套用实例资源模板、属性表或规格示例，跳过产品文档确认步骤。

## 须另查官方资料

- 云原生 API 网关与 AI 网关的具体产品入口、功能范围、开通、部署方式、是否提供 ROS 资源及资源名称：查[产品指南](https://help.aliyun.com/zh/api-gateway/)及对应产品文档；本页不列完整能力枚举。
- 专享网关实例与两类产品的官方对应关系、适用版本、地域与配额：现有摘录未说明，使用前须核实，不得从 ROS 属性或输出推断。
