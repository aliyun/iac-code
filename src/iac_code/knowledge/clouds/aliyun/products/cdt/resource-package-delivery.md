# 条件创建 CDT 资源包与交付核对

本页说明按环境条件创建 `ALIYUN::CDT::ResourcePackage`、输出订单信息、交付前的核对项，以及字段存疑或工具故障时的处理。属性取值约束见[购买 CDT 资源包](knowledge://clouds/aliyun/products/cdt/resource-package.md)。

## 按环境条件创建

- 条件开关是 ROS 通用编排能力，不是 CDT 产品限制：在 `Conditions` 中用 `Fn::Equals` 比较模式参数与指定环境值，再在资源上声明同名 `Condition`；不需要条件时省略该字段。
- 条件名必须已在 `Conditions` 中定义；引用条件创建资源的输出须声明同一 `Condition`，否则条件不成立时输出会引用不存在的资源。

## 输出订单与实例标识

- 本资源可用输出属性仅 `InstanceId`（资源包实例标识）与 `OrderId`（创建产生的订单标识），见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdt-resourcepackage)；追踪订单、对账用 `OrderId`，标识资源包实例用 `InstanceId`。
- 写法：`{"Fn::GetAtt": ["<资源逻辑ID>", "OrderId"]}`。第一个元素必须是本模板已声明的资源逻辑 ID；不得使用摘要未列出的属性名，确需其他属性先查官方 schema。
- `Ref` 与 `Fn::GetAtt` 的合法目标集合不同：`Ref` 可指向已声明资源、已声明参数或支持的伪参数（清单以 ROS 官方文档为准）；`Fn::GetAtt` 只能取已声明资源的合法属性，不能把参数或伪参数当作被取属性的资源。两条规则分别适用，不得合并。

## 交付前核对

- 回读模板确认可解析，资源 `Type` 精确为 `ALIYUN::CDT::ResourcePackage`，每个资源都明示 `Properties`。
- 必填属性齐全且类型匹配：`Capacity`（integer）、`Pack`（string）、`Region`（string，区域组枚举内），均位于该资源 `Properties` 下；具体范围与枚举见[购买 CDT 资源包](knowledge://clouds/aliyun/products/cdt/resource-package.md)，字面量与参数传入同样受这些约束。
- 输出只取 `InstanceId` / `OrderId`，`Fn::GetAtt` 与 `Ref` 的目标均已声明；条件创建时资源与输出的 `Condition` 名均已在 `Conditions` 中定义。
- 未添加用户未要求的资源、输出或可选属性（如 `ISP`）；用户明确指定的逻辑 ID、参数名、输出名与引用表达式逐字保留。通用模板与参数规则见[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)、[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 在线校验（如 `ValidateTemplate`）依赖网络，无法执行时如实说明，不宣称已通过在线校验；本知识库支撑模板生成与离线核对，不代表库存、购买权限、部署或运行时健康已验证。

## 字段存疑时的查询顺序与工具选择

1. 先查主入口与[购买 CDT 资源包](knowledge://clouds/aliyun/products/cdt/resource-package.md)已核实的离线官方摘要。
2. 未覆盖、怀疑版本差异或需要确认属性时，查官方 schema：`aliyun_api`（`product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "ALIYUN::CDT::ResourcePackage"}`）。若环境将 API 元数据/文档工具暴露为 `aliyun_api_doc`，可用 `product="ros"`、`action="GetResourceType"`、`detail="summary"`，并按该工具的参数 schema 指明目标资源类型。以环境实际可用的工具名为准；查询始终针对 `ALIYUN::CDT::ResourcePackage`，不发不带资源类型的泛查询。
3. 产品说明与套餐取值用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；`Pack` 取值结合询价 `getPrice` 载荷的 `components` 字段确认；摘要不足时用 `web_fetch` 获取完整官方文档。

## 瞬时故障与离线回退

- 元数据临时不可用（如提示 API metadata temporarily unavailable）：短暂等待后将同一调用原样重试一次；仍失败则如实报告临时故障，依据已核实的离线官方摘要继续，不得据此判定 API 不受支持或改写字段结论。
- 网络/DNS 不可用（如 name resolution 失败）：回退到已核实的离线知识；未覆盖字段（如 `Pack` 的具体取值）应说明需查询官方 schema，不凭记忆编造。
- 任务必需但取值或约束无法确认的字段，在交付说明中明示未知，不臆造。
