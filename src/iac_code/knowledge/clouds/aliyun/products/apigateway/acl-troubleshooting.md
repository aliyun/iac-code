# 排查已有实例的访问控制

用 `DATASOURCE::ApiGateway::Instance` 查询已有实例的 ACL，必填 `InstanceId`，见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)使用的 `ALIYUN::ApiGateway::Instance` 不返回 ACL 字段（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）。

## 字段语义与核对顺序

[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)对这四个输出的定义：

- `AclStatus`：是否开启访问控制功能，即启用状态。
- `AclType`：访问控制的类型。
- `AclId`：访问控制策略 ID；`AclName`：访问控制策略名称。二者标识策略，不表示启用状态。

排查时按以下顺序核对：

1. **确认查的是目标实例**：先按[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)确认 `InstanceId` 绑定到目标实例，而不是环境/交付开关或其他资源输入。来源绑错时，后续状态、类型与策略结论都属于另一个实例。
2. **先核对 `AclStatus`**：确认访问控制是否开启。这是决定“要不要继续按已开启的 ACL 排查”的第一道分支，不能跳过，也不能用策略标识代替。
3. **再核对 `AclType`**：确认访问控制类型是否符合预期。不要从字段名推断具体类型枚举；需要写比较表达式时先查官方定义与实例实际返回。
4. **再核对 `AclId`、`AclName`**：定位关联的策略并与预期策略比对。策略 ID/名称存在不等于访问控制已开启；未开启时，不要据此认定实例正在拦截或放通请求。
5. **需要变更或验证时**：数据源只读，不创建、不修改、不绑定 ACL。调整访问控制要在 API 网关的访问控制功能侧完成（入口见[产品指南](https://help.aliyun.com/zh/api-gateway/)），变更后重新查询实例确认状态；请求是否放通须用实际请求验证。

## 只读边界与易错点

- **ACL 不等于 VPC 授权**：这四个字段不描述 VPC 授权；为专有网络内 ECS/SLB 后端配置授权是 `ALIYUN::ApiGateway::VpcAccessConfig` 的职责，见[排查 VPC 授权配置](knowledge://clouds/aliyun/products/apigateway/vpc-access-troubleshooting.md)，不要把 ACL 查询当作授权已完成。
- **结果是查询时刻的快照**：对时效敏感的访问决策，先按[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)确认 `RefreshOptions` 与查询时点，避免把旧查询当作当前状态。
- **四个字段不给出策略条目内容或运行时拦截根因**：策略是否覆盖调用方、匹配顺序与下游链路问题须另查官方资料与运行时诊断，不能从这四个字段推断。

## 须另查官方资料的部分

- `AclStatus`、`AclType` 的具体取值本页不列出：写比较表达式或条件判断前查[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)与实例实际返回，不要假设字面量或自造类型枚举。
- 运行时拦截/放通的根因不在本数据源输出里；变更入口见[API 网关产品指南](https://help.aliyun.com/zh/api-gateway/)，具体 ACL 操作文档以官方产品指南为准。
