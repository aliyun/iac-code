# 核验模板字段与引用

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

本页适用于生成或修改包含 `ALIYUN::ApiGateway::Instance`、`DATASOURCE::ApiGateway::Instance` 的 ROS 原生 JSON 模板时的字段核验、工具失败处置与交付前离线校验。目标是避免把未核实字段、错误资源类型的输出属性、超出请求的参数字段或环境网络问题误判为产品约束；本页只覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。常规场景按对应专题末尾的核对清单完成校验即可交付；本页用于开放交付的完整核验、未覆盖或被截断字段的核对与工具失败处置，不必在每次常规改写时通读。

## 五步操作

1. **读取知识页**：用 `read_file` 按完整 `knowledge://` 绝对路径读取。先读[产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)确定资源选型，再只读取模板实际用到的资源类型对应专题：[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)或[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)；仅含数据源的模板无需读新建专题。
2. **核对字段顺序**：本入口与专题的离线官方摘要 → 官方资源文档 → ROS `GetResourceType`。专题已标注按官方正文核实的字段可直接采用，无需联网复核：创建约束见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)，刷新语义与输出归属见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。只有仍未覆盖、被截断或版本冲突的约束（如 `AutoPay` 英文摘要的账户前提）才查官方文档或 `GetResourceType`，不得凭记忆补值；仍无法确认时在交付说明中明确指出，不得臆造取值。
3. **处理 `GetResourceType` 临时失败**：元数据提示 `temporarily unavailable` 时，短暂等待后对同一调用重试一次；仍失败则报告临时性失败并改用本地知识页继续，不要据此判定 API 不受支持或改用猜测值。
4. **处理文档查询失败**：DNS/网络错误（如 `Temporary failure in name resolution`）属环境网络限制而非关键词错误：不要循环换关键词重试，改用本地知识页与离线官方资料继续，并标注未核实字段。API 文档工具提示产品没有可用 API 版本（如 `No valid Alibaba Cloud API version is available for ApiGateway`）时，同样属工具元数据限制，不代表 ROS 类型或字段不存在：不要凭记忆猜测版本号或反复换参数重试，直接改用本地知识页与官方 ROS 文档链接，未核实字段照实标注。
5. **解析并复核模板**：写入后先用 Python `json` 模块（`json.load` / `json.loads`）确认 JSON 可解析（`ROSTemplateFormatVersion` 应为 `2015-09-01`），再按业务专题核对产品字段、枚举、条件必填、输出归属与参数字段最小化。JSON 语法通过只证明结构可解析，不证明库存、权限或产品语义。

## 产品离线校验清单

- 产品字段只按模板用到类型的对应专题逐项核对，未用到的类型不必读取其专题：[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)覆盖四项必填、枚举、`PrePaid` 条件必填 `PricingCycle`、`Duration` 周期分支、命名与 `Tags` 约束；[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)覆盖数据源必填 `InstanceId`、`RefreshOptions` 取舍与输出归属。枚举取值必须在专题列出的官方枚举或 schema `AllowedValues` 内。
- 每个 `Ref` 目标是已声明资源、已声明参数或支持的 ROS 伪参数；每个 `Fn::GetAtt` 的第一元素是已声明资源逻辑 ID，第二元素属于该资源类型的合法输出属性。
- 仅写入模板明确需要、必填或条件必填的属性，不主动补齐可选默认值；也不因本产品约束删除模板中其他非目标资源。
- **输出字段同样最小化**：调用方要求保留其余字段或限定输出内容时，`Outputs` 各项只保留题面写出的字段（如 `Value`、`Condition`），不自行添加 `Label`、`Description`。[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)中「所有输出变量必须定义 Label」属开放交付的控制台体验要求，与调用方保留约束冲突时以调用方要求为准，不必为此另读通用页。
- **参数字段同样最小化**：调用方明确限定字段集合或要求不添加额外元数据时，参数定义只保留 `Type` 与调用方明确写出的字段（如 `Default`、`AllowedValues`、`NoEcho`、`Label`、`AssociationProperty`），未要求的 `Description` 等说明类字段不要自行添加。[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)把 `Label`、`AssociationProperty` 等作为控制台体验要求，适用于开放交付的完整模板；与显式最小字段约束冲突时以调用方要求为准；调用方已给出命名与字段约束时直接按其执行，无需再读该通用参数页，仅开放交付或约束未覆盖时参考，本页不重复其通用规则。
- 以上只覆盖模板结构与字段合法性，不宣称库存、权限、部署或运行时健康已验证。

## 官方资源定义

- `ALIYUN::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991
- `DATASOURCE::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance

模板整体结构、条件函数与参数元数据分别见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
