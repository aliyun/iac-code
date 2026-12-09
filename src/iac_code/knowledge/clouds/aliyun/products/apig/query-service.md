# 查询与引用已有服务（DATASOURCE::APIG::Service）

返回产品入口：[云原生API网关（APIG）](knowledge://clouds/aliyun/products/apig/apig.md)。本页说明用 `DATASOURCE::APIG::Service` 只读查询一个已有服务时的定位方式、依赖顺序、栈更新刷新策略与条件化查询。属性约束依据[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)。

## 复用已有资源还是同栈创建后查询

数据源按必填的 `ServiceId`（string）只读查询服务详情，不创建、不修改资源，供输出与其他资源引用。

- **复用模板外已有服务**：`ServiceId` 用 `Ref` 引用字符串参数，由调用方提供服务 ID；此时不要声明 `ALIYUN::APIG::Service` 重复创建。
- **同栈先创建后查询**：`ServiceId` 用 `Fn::GetAtt` 引用服务资源的 `ServiceId` 输出，引用表达式本身建立隐式依赖（ROS 先创建服务、后执行查询）；需要显式声明顺序时可在数据源上加 `DependsOn` 指向服务资源。创建侧的来源选择与条件必填见[在网关下创建服务](knowledge://clouds/aliyun/products/apig/create-service.md)。

同栈“先建后查”的最短引用片段（占位符替换为用户指定的逻辑 ID；用户明确指定的命名与引用表达式逐字保留，优先于示例写法）：

```json
"ServiceId": { "Fn::GetAtt": ["<服务资源逻辑ID>", "ServiceId"] }
```

典型依赖链：网关 ID（参数）→ `ALIYUN::APIG::Service` → `DATASOURCE::APIG::Service` → `Outputs`，最后在 `Outputs` 中用 `Fn::GetAtt` 引用数据源或资源的返回字段。

## 栈更新时的刷新策略

`RefreshOptions`（string，可选）仅数据源支持，服务资源没有该属性，写入服务资源不合法。AllowedValues：`Always`、`Never`。`Never` 表示栈更新时不刷新该数据源；`Always` 的完整语义与默认值在离线摘要中截断，使用前查官方文档。需要栈更新时反映服务最新状态还是保持查询结果稳定，据此选择；未核实语义前不要凭猜测填写，也不要依赖默认刷新行为做设计判断。

## 输出与条件化查询

- 数据源 `Fn::GetAtt` 可用输出属性为[创建专题](knowledge://clouds/aliyun/products/apig/create-service.md)所列服务资源的全部输出，另加 `SourceType`。需要读出服务来源类型时只能走数据源；`GatewayId` 输出可确认服务归属的网关。
- `Fn::GetAtt` 第一个元素必须是已声明资源的逻辑 ID，属性名须在对应类型的输出清单内；参数与伪参数不能作为被取属性的对象。
- 按环境选择是否创建或查询时，资源/数据源与引用其属性的 `Outputs` 使用同一 `Condition`；条件不成立时资源不创建，输出也不得引用其属性。

带条件的最短片段（占位符须替换为用户指定的逻辑 ID、参数名与条件名）：

```json
"<查询逻辑ID>": {
  "Type": "DATASOURCE::APIG::Service",
  "Condition": "<环境条件名>",
  "Properties": { "ServiceId": { "Ref": "<服务ID参数名>" } }
}
```

对应输出用 `Fn::GetAtt` 取数据源字段并带同一 `Condition`；查询同栈服务时把 `Ref` 换成 `{"Fn::GetAtt": ["<服务资源逻辑ID>", "ServiceId"]}`。
