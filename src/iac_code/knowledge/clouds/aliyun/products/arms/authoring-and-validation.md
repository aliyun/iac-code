# 编写判断、字段查询与校验

本页适用于围绕 `ALIYUN::ARMS::Rum` 与 `DATASOURCE::ARMS::XTraceApp` 编写与离线校验 ROS 模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`），不得据此删除或改写模板中既有的非目标资源；验证边界为模板生成与离线校验，不代表已验证云端库存、权限、部署或运行时健康。

## 命名与引用

- 命名保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref`/`Fn::GetAtt` 使用这些 ID；不得改名、加后缀或用示例名替代。本规则优先于任何示例写法。
- `Ref`：可引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::Region`、`ALIYUN::StackId`）；引用资源时的具体返回值与可用伪参数列表以官方文档为准。
- `Fn::GetAtt`：形式 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`，只能取已声明资源的合法返回属性（见[创建 RUM 真实用户监控应用](knowledge://clouds/aliyun/products/arms/create-rum-app.md)与[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)）；参数与伪参数不能作为被取属性的对象。两个运算符的合法目标分别核对，不得合并为同一组。
- 显式取值：用户文字指定的取值、资源模式、版本或规格落实到对应 ROS 属性，即使等于服务默认值也显式写入；这与「不主动补齐可选默认值」不冲突——前者是用户要求，后者是未经要求。
- 范围与元数据优先级：用户限定模板范围（如仅使用指定资源、属性或输出）时只交付要求的内容，不添加未要求的资源、输出或元数据，不改动未授权部分。参数的 `AssociationProperty` 等元数据仅在核实官方支持取值后填写，未确认时省略，不得自拟取值；输出的 `Label`、`Description` 等同样不主动补齐。本规则优先于「所有参数都添加 AssociationProperty」等通用最佳实践。

## 条件一致性

- 按条件创建或查询时，在 `Conditions` 中用 `Fn::Equals` 比较模式参数的 `Ref` 与其某个允许值，在对应资源上挂 `Condition`；引用该资源属性的输出挂相同条件，避免条件不成立时引用未创建的资源。最小局部片段见[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)。
- 用户要求为每个允许值声明条件时，即使暂无资源或输出引用，也逐项声明并核对函数与操作数顺序。

## 字段查询顺序与工具选择

1. 优先使用主入口与专题已核对的字段、枚举与约束（来自官方离线摘要）。
2. 先确认当前环境实际可用的工具列表，再决定查询路径：
   - `aliyun_doc_search`：官方文档搜索，ROS 主题传 `category_id=28850`，用于定位官方资源文档与字段说明。
   - `aliyun_api_doc`：查询 API 出入参契约（如 `GetResourceType`、`ValidateTemplate` 的用法说明），不要假定它返回实时资源属性 schema。
   - `aliyun_api` 等实际调用工具：获取实时属性 schema（如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`）与模板校验。执行环境未必提供 `aliyun_api`/`ros_stack`，缺失时不要尝试调用或重试，直接改用离线官方知识与本地校验。
3. 未覆盖字段、嵌套项结构、版本差异或需官方确认的取值（如 Rum 的 `Tags` 列表项子字段、`RealRegionId` 取值字符串，XTraceApp 的 `RefreshOptions` 默认值与 `Always` 完整语义）：按上述路径查官方 schema 或资源文档；来源 URL 仅用于溯源，不联网抓取；API/SDK 的参数字段不能用来推断 ROS 属性层级，一切以 ROS 资源 schema 为准；无法确认时明确标注「未经官方 schema 确认」，不得猜测取值或虚构属性。

## 重试边界

- 工具不存在或环境不支持：不是临时故障，不重试，直接改走离线路径。
- 工具存在但返回临时不可用（如 API 元数据暂不可用）：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败并基于离线知识继续，不得把该 API 当作不支持或资源类型不存在，也不反复重试。
- 在线文档搜索遇网络/DNS 解析失败：不反复重试，改用离线官方知识；无法确认的字段按上文标注。

## 离线校验

实时调用工具可用时用 ROS `ValidateTemplate` 校验模板；不可用时以本地离线校验为交付的可验证标准：用 python3 `json` 模块解析模板（YAML 用等价解析器），逐项断言：

1. 模板为合法 JSON/YAML，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. 资源 `Type` 拼写正确；必填属性齐全（Rum 的 `AppName`、`SiteType`；XTraceApp 的 `Pid`）。
3. 枚举取值合法（`SiteType`、`RefreshOptions`）；长度约束与官方一致；条件必填满足（`android` 时含 `PackageName`）。
4. `Fn::GetAtt` 指向已声明资源且属性名在其返回列表内；`Ref` 目标为已声明资源、参数或支持的伪参数。
5. 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留；未添加未要求的内容，未改动未授权部分。
6. 带 `Condition` 的资源与引用其属性的输出挂相同条件。

本地校验通过仅证明结构与引用正确，不宣称云端校验、部署或运行时结果。
