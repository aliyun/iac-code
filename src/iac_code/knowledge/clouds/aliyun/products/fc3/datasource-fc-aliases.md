# DATASOURCE::FC::Aliases（FC 服务别名数据源）

返回主参考：[函数计算 FC 3.0（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。通用模板规则（逻辑 ID 逐字保留、`Ref` 与 `Fn::GetAtt` 的合法目标、最小属性补充）见主参考；完整 ROS JSON 示例在主参考“DATASOURCE::FC::Aliases”章节，本页不重复完整模板。

## 用途与适用条件

`DATASOURCE::FC::Aliases` 是只读数据源：按服务名查询该服务下已存在的别名，把结果供栈内输出或后续引用使用。它不创建、修改或删除别名，也不改动服务与函数，因此不需要声明 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 等管理资源。

适用前提：

- 目标服务与函数已在目标账号、地域中存在，名称由调用方提供（通常声明 `String` 参数后用 `Ref` 引用）；本栈不重复创建它们。
- 类型命名空间是 `DATASOURCE::FC`（不是 `FC3`），输入按 `ServiceName` 定位。FC3 没有 Service 层级，面向 FC3 函数级对象时应另行核对对应数据源类型与属性，不要套用本类型字段。
- 服务是否存在、调用方是否具备读取权限、别名列表是否非空，都是账号侧事实；模板生成与离线校验不能证明，需由部署方在目标账号核实。
- 只读查询不需要为“查不到结果”预设别名名称或数量，也不要在模板中硬编码列表索引。

## 属性与输入约束（官方属性摘要）

三个属性都位于资源 `Properties` 顶层，没有包装对象，也没有函数名属性：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `ServiceName` | String | 是 | 服务名称。属性摘要未列长度或字符限制，需要精确边界时查目标官方类型页 |
| `Prefix` | String | 否 | 名称前缀过滤：返回的别名名称必须以 `Prefix` 开头（如 `Prefix` 为 `a` 时只返回以 `a` 开头的别名）。不需要过滤时不写 |
| `RefreshOptions` | String | 否 | 栈更新时该数据源的刷新策略，允许值仅 `Always`、`Never`；`Never` 表示更新栈时不刷新数据源。默认值未在摘要中确认，用户未要求时不主动写入 |

- 不要按 FC3 的 `FunctionName` 习惯或 FC API/SDK 请求参数添加属性表未列出的字段；ROS 层级只以该数据源官方类型页为准。
- 摘要未覆盖的过滤维度或约束（例如其他筛选字段、长度限制）使用前查官方类型页；仍无法确认时在交付说明中标注未确认，不要猜测取值。
- 仅补充用户要求、必填或条件必填的属性：`Prefix`、`RefreshOptions` 属可选能力，只在用户明确要求过滤或指定刷新策略时写入。

## 可引用输出

`Fn::GetAtt` 返回值：`AliasNames`（别名名称列表）、`Aliases`（别名详情列表）。

- 只需要名称时用 `AliasNames`，例如在 `Outputs` 中写 `{"Fn::GetAtt": ["<数据源逻辑ID>", "AliasNames"]}`；第一个元素必须是已声明的数据源逻辑 ID，不能是参数名或伪参数。
- `Aliases` 列表项的内部字段未在属性摘要中展开，需要其中某个字段时先查官方类型页确认结构，不要凭 FC API 返回体推断字段名或层级。
- 需要服务名本身时 `Ref` 传入的参数；不要把管理资源的返回值属性名（如 `ServiceId`）当作本数据源的输出。
- 别名数量、顺序与是否存在由账号现状决定，输出为空列表不代表模板错误。

## 查询与排错顺序

1. 先读主参考与本页已核对的字段，离线即可使用，不需要联网重查。
2. 字段未覆盖或存在版本差异时，查该数据源官方类型页（见“官方来源”），或用 API 元数据工具按完整类型名 `DATASOURCE::FC::Aliases` 查询资源定义；类型名要写全命名空间，缺省或拼错会查不到。
3. 先判断错误性质：域名解析失败、元数据 “temporarily unavailable” 属瞬时故障，按工具提示稍候重试同一调用一次；仍失败则如实报告瞬时故障，不要据此断言该类型不存在或改用未核实字段。类型名拼写错误、缺少查询参数属输入问题，重试无效，应修正输入后重查。
4. 权限、配额、服务与别名是否存在属账号侧前提，文档查询不能证明，交由部署方在目标账号核实。

## 校验要点

- 资源类型为 `DATASOURCE::FC::Aliases`，显式写出 `Properties`，必填 `ServiceName` 已提供且引用已声明参数或资源。
- 用户指定的逻辑 ID、参数名、输出名逐字保留；`Ref` 目标是已声明资源/参数/支持的伪参数，`Fn::GetAtt` 目标是已声明数据源且属性在 `AliasNames`、`Aliases` 之内。
- 未主动添加 `Prefix`、`RefreshOptions` 等可选属性；写入 `RefreshOptions` 时取值只能是 `Always` 或 `Never`。
- 未凭 FC API 参数推断 ROS 层级，未添加属性表未列出的字段。
- 本页仅支撑模板生成与离线校验；库存、权限、部署与运行时健康未经验证。

## 官方来源

- [DATASOURCE::FC::Aliases 类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)
- [ALIYUN::FC::Service 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)
