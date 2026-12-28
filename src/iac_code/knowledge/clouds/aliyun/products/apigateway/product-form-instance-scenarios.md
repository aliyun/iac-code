# 区分产品形态与实例适用场景

## 官方能力定位

[产品指南](https://help.aliyun.com/zh/api-gateway/)说明阿里云 API 网关是 Higress 的企业版，并划分为两个产品：

- **云原生 API 网关**：将 API 管理、流量网关与微服务网关能力深度整合，定位为高性能、高扩展性的网关；业务目标是以网关整合 API 管理、流量与微服务能力时，先按该产品定位核对交付方式。
- **AI 网关**：面向 AI 场景全新打造，统一代理大模型 API 与 MCP Server，并提供集成与治理能力；业务目标是代理或治理大模型 API、MCP Server 时，先按该产品定位核对交付方式。

这两个名称是产品能力定位，不是 ROS 资源类型，也不是资源逻辑 ID。方案中不要把产品名改写成 `ALIYUN::ApiGateway::CloudNativeGateway`、`ALIYUN::ApiGateway::AIGateway` 这类未在本目录出现的类型；资源类型仍须逐字使用官方定义。

## 本目录实例指引的适用边界

- [实例资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)说明 `ALIYUN::ApiGateway::Instance` 用于创建并管理专享网关实例；是否采用、必填属性与更新边界见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)与[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。
- [数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)说明 `DATASOURCE::ApiGateway::Instance` 只按必填 `InstanceId` 查询单个已有实例，输出覆盖规格、计费、网络与访问控制等只读信息；绑定与刷新边界见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- `ALIYUN::ApiGateway::Signature` 只处理后端签名，`ALIYUN::ApiGateway::VpcAccessConfig` 只处理专有网络后端授权；它们不能替代产品形态选择，也不能证明 AI 网关或云原生 API 网关能力已交付。

专享网关实例与两类产品的对应关系尚未确认。`InstanceType`、`InstanceSpec` 或数据源输出不足以确定产品形态。

## 决策顺序

1. **确认交付路径**：查[产品指南](https://help.aliyun.com/zh/api-gateway/)及对应产品文档，确认控制台、API 或 ROS 交付方式及是否需要专享实例。两类能力同时出现时逐项核实。
2. **选择资源**：新建专享实例用 `ALIYUN::ApiGateway::Instance`，查询已有实例用 `DATASOURCE::ApiGateway::Instance`。部署后核对实际返回及功能状态。
3. **核对约束**：创建、更新和查询分别见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)、[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)与[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。

## 须另查官方资料

- 云原生 API 网关与 AI 网关的具体产品入口、功能范围、开通、部署方式、是否提供 ROS 资源及资源名称：查[产品指南](https://help.aliyun.com/zh/api-gateway/)及对应产品文档；本页不列完整能力枚举。
- 专享网关实例与两类产品的官方对应关系、适用版本、地域与配额：现有摘录未说明，使用前须核实，不得从 ROS 属性或输出推断。
