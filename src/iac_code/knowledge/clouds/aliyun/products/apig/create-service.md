# 在网关下创建服务（ALIYUN::APIG::Service）

返回产品入口：[云原生API网关（APIG）](knowledge://clouds/aliyun/products/apig/apig.md)。本页说明用 `ALIYUN::APIG::Service` 把后端来源登记为已有云原生API网关下的服务时，如何按来源类型补齐属性、控制写入范围并取输出。属性约束依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)。

## 前提与依赖

- 服务必须挂在已有网关实例下：`GatewayId`（string）必填，通常用 `Ref` 引用调用方提供的网关 ID 参数；该资源不创建网关，网关实例的 ROS 类型未在离线材料中核实，需要同栈创建网关时先查官方文档或 GetResourceType（见[字段核验与工具选择](knowledge://clouds/aliyun/products/apig/schema-verification.md)）。
- 服务创建后用 `Fn::GetAtt` 取 `ServiceId` 供下游数据源或输出引用，串接方式与依赖顺序见[查询与引用已有服务](knowledge://clouds/aliyun/products/apig/query-service.md)。

## 按后端来源选择 SourceType 并补齐条件必填项

`SourceType`（string，可选）决定服务来源与条件必填项，AllowedValues：`DNS`、`K8S`、`MSE_NACOS`、`FC3`、`SAE_K8S_SERVICE`、`VIP`、`AI`、`AGENT`。按后端实际形态选择取值：

- 后端是域名或固定地址列表：选 `DNS` 或 `VIP`，用 `Addresses` 提供地址，`ServiceName`（string）必须手动填写；官方摘要标注可选不代表可省略。
- 后端在容器或注册中心中：`K8S` 表示 K8S 服务，`Namespace`（string）即其命名空间；`MSE_NACOS` 表示 MSE Nacos 来源，必须填写服务分组 `GroupName`（string，同属“标可选实为条件必填”），`Namespace` 在该来源下的完整语义离线摘要截断，使用前查官方 schema。
- AI 服务：选 `AI`，`ServiceName` 必须手动填写，并可配置 `AiServiceConfig`（map，仅 `SourceType=AI` 时适用）；内部字段未覆盖，使用前查官方 schema。
- `FC3`、`SAE_K8S_SERVICE`、`AGENT` 的专属条件未在离线摘要给出，使用前查官方 schema；`Qualifier`（string，函数版本或别名）的适用来源类型同样未注明，需要时查官方文档，不要凭名称推断。

最短局部示意（仅展示 `MSE_NACOS` 来源的条件必填组合，占位符须替换为用户指定的参数名与实际取值，其余来源按上文条件补齐，片段不能直接部署）：

```json
"Properties": {
  "GatewayId": { "Ref": "<网关ID参数名>" },
  "SourceType": "MSE_NACOS",
  "GroupName": "<服务分组名称>"
}
```

## 写入范围与配置边界

- 可选字段（`Addresses`、`AiServiceConfig`、`Qualifier`、`ResourceGroupId`）仅在用户要求或满足启用条件时写入，不主动补齐可选默认值；用户以文字明确指定的模式、版本或规格即使等于服务默认值也显式写入。
- `Addresses`（list，可选）：服务地址列表，长度 Min 0、Max 10，超过 10 项不合法；列表项内部结构未覆盖，使用前查官方 schema。
- `ResourceGroupId`（string，可选）：资源组 ID，仅在需要指定资源组时写入。
- 标注“未覆盖/截断”的字段按[字段核验与工具选择](knowledge://clouds/aliyun/products/apig/schema-verification.md)核实后再写入，不得凭猜测填写；嵌套字段（`AiServiceConfig` 内部、`Addresses` 列表项）须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。

## 参数提供与元数据

网关 ID、地址、服务名等环境值由调用方参数提供时，`Ref` 引用已声明参数即可。APIG 相关参数（如网关 ID）的 `AssociationProperty` 取值未在离线材料核实：先查[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)的高频参考表，表外取值按该页指引核对官方文档，不得凭资源类型名拼造；即使模板规范要求为所有参数添加该字段，无法核实时也只省略该字段并在交付说明中注明，`Label`、`Description` 等其余参数规范照常执行。

## 输出与易错边界

- `Fn::GetAtt` 可用输出属性：`Addresses`、`AiServiceConfig`、`GatewayId`、`GroupName`、`Namespace`、`Qualifier`、`ResourceGroupId`、`ServiceId`、`ServiceName`。
- `SourceType` 不在服务资源的输出清单内，对其执行 `Fn::GetAtt` 取 `SourceType` 不合法；需要读出服务来源类型时经[数据源查询](knowledge://clouds/aliyun/products/apig/query-service.md)。
- `ServiceId` 仅是输出属性，写入 `Properties` 不合法；同栈数据源通过该输出定位刚创建的服务。
- `ServiceName`、`GroupName` 的“可选”标注带有来源条件，漏填会在对应来源下失败。
