# 购买 CDT 资源包

本页说明用 `ALIYUN::CDT::ResourcePackage` 新购资源包的配置决策与边界，属性、约束与输出依据[官方 ROS 资源参考](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdt-resourcepackage)（ROS 开发者参考 / GetResourceType 摘要）。按环境条件创建、输出与交付核对见[条件创建资源包与交付核对](knowledge://clouds/aliyun/products/cdt/resource-package-delivery.md)。

## 新购还是沿用已有资源包

- 该资源用于新购资源包，创建成功会产生订单（输出 `OrderId`）；官方 schema 未提供导入或绑定已有资源包的属性，不能用它接管已有实例。
- 账号已有可用资源包且容量足够时，不必在模板中重复声明，避免重复下单；确需新购时再声明该资源。需要在模板中体现已有资源包时，把调用方提供的实例标识作为参数传入，而不是用本资源重新购买。
- 资源可独立声明，官方摘要未列出对其他 ROS 资源类型的依赖，也没有属性间的条件联动；按环境条件创建属 ROS 通用编排能力，不是 CDT 产品限制。
- 资源包属购买类资源：离线核对通过不代表库存、售卖或购买权限可用，下单结果以线上返回为准。

## 容量、规格与区域组怎么定

- `Capacity`（integer，必填）：资源包容量，官方 Range 为 Min 50、Max 102400；字符串、非整数或越界取值都不合法。摘要未注明计量单位，单位以官方文档为准，不要按字段名猜测。
- `Pack`（string，必填）：资源包规格。官方说明取值从询价（`getPrice`）请求 payload 的 `components` 字段获取；schema 未记录固定枚举，不得凭记忆或字段名编造。`components` 是询价 API 的载荷字段，不是本资源的 ROS 属性，不要写进 `Properties`。规格与价格随售卖情况变化，下单前以官方询价结果为准。
- `Region`（string，必填）：生效区域组，AllowedValues 为 `chinese-mainland`、`asia-pacific`、`europe`、`north-america`、`south-america`、`middleeast`、`finance-cloud`。它不是 `cn-hangzhou` 这类常规地域 ID，`cn-*` 形式不在 AllowedValues 内，直接填入会校验失败。某个场景选用的区域组只是该场景的选择，不能推广为产品的全局限制。
- `ISP`（string，可选）：运营商属性，摘要未记录取值约束与启用条件；仅在用户明确要求且取值先经官方 schema 或文档核实时写入，未要求时不写入，不主动补齐可选默认值。
- 用户以文字明确指定的容量、规格或区域组要落实到对应属性并显式写入，即使与服务默认值一致；只补充用户要求、必填或条件必填的属性。任务必需但取值或约束未确认的字段，先按[条件创建资源包与交付核对](knowledge://clouds/aliyun/products/cdt/resource-package-delivery.md)的查询顺序核实，无法确认时在交付说明中明示，不臆造。

## 资源依赖与属性写法

- 属性均直接位于 `Resources.<逻辑ID>.Properties` 下（扁平结构），摘要没有嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数名推断 ROS 层级。涉及嵌套字段时须以官方 schema 为准，写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。
- 三个必填属性由调用方通过参数（`Ref`）或字面量提供：`Capacity` 对应 `Number` 参数，`Pack`、`Region` 对应 `String` 参数，参数类型须与属性类型匹配；`Ref` 目标必须已在 `Parameters` 中声明，字面量同样须满足上述范围与枚举。
- 参数级元数据（`Default`、`AllowedValues`、`MinValue`/`MaxValue`、`AssociationProperty` 等）仅按用户明确指定或任务必需写入；资源属性自身的约束始终生效，不因参数未重复声明而放宽。
- 最短局部片段（占位符须替换为实际声明的参数名，仅说明结构，不是完整模板）：

```json
"Properties": {
  "Capacity": { "Ref": "<Number参数名>" },
  "Pack": { "Ref": "<String参数名>" },
  "Region": { "Ref": "<String参数名>" }
}
```
