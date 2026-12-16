# 核实 Datasource 字段与校验模板

返回 [PAI 特征平台主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)。

## 何时采用

需要确认 `ALIYUN::PaiFeatureStore::Datasource` 的必填项、枚举、长度、更新许可或返回属性，或要写入离线材料未覆盖的细节（`Config` 内部键值、各类型 `Uri` 格式、上游实例与工作空间的 ROS 资源类型）时，先按本页核实再写模板。流程可复用于其他 ROS 产品，替换目标资源类型即可。

## 查询顺序与工具区分

1. 先用[主入口](knowledge://clouds/aliyun/products/paifeaturestore/paifeaturestore.md)与[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)中已核实的结论；字段定义以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)为准。变更已有资源时，另按[迁移数据源与规划配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)核对更新许可与资源归属。
2. 权威 schema 查询：ROS `GetResourceType`，`ResourceType` 传 `ALIYUN::PaiFeatureStore::Datasource`（会话提供 `aliyun_api` 时经其调用）。ROS 的模板、资源类型、模块是全局资源，任意地域查询结果相同，查一个地域即可，不要遍历地域列表。
3. 区分元数据工具：`aliyun_api_doc` 查 `GetResourceType` 时只返回该 API 自身的入参/响应契约，不接受 `ResourceType` 入参，不能替代上面的资源 schema 查询。
4. 官方文档细节（如 `Config` 键值、各类型 `Uri` 格式）：用 `aliyun_doc_search`（ROS 传 `category_id=28850`），摘要不够再获取完整官方文档。
5. 离线兜底：iac_code 自带的离线官方资源索引 `iac_code/tools/cloud/aliyun/ros_validation/data/ros_official_resource_index.json` 含本资源条目与官方文档 URL，元数据接口不可用时可作离线核实来源。定位文件时按该相对路径在工作副本或已安装的 `iac_code` 包目录下逐级 `ls`（源码布局常为 `<工作目录>/src/iac_code/...`），不要从文件系统根目录递归 `glob` 全盘搜索，那样容易触发命令超时而拿不到结果。读取时用 Python `json` 先判断顶层是列表还是字典再筛选，不要假定固定结构；只输出匹配 `ALIYUN::PaiFeatureStore::Datasource` 的条目，避免整份索引刷屏。

## 工具可用性判断

- 以当前会话实际提供的工具列表为准；技能或文档提及的工具名（如 `aliyun_api`、`ros_validate_template`、`web_fetch`）不代表当前环境可用。工具未提供时不调用，改用已核实的离线知识，并在交付中说明未确认项与未执行的云端校验。
- 工具已提供但出现临时故障（如 DNS 解析失败、元数据暂时不可用）时，不据此认定该 API 不受支持；改用离线来源并如实说明未确认项。

## 输入参数与引用复核

模板包含外部输入、多个同类资源或条件输出时，先记录调用方明确指定的参数名、属性绑定和返回属性，再核对其余输入，避免参数已经声明却绑定到错误对象。

1. **先固定“资源标识 → ROS 类型”映射。** 调用方用某个名称指定本产品的 Datasource 时，保留该名称作为 `Resources` 中的资源逻辑 ID，将 `Type` 设为 `ALIYUN::PaiFeatureStore::Datasource`；不能用类型末段 `Datasource` 替换调用方给出的名称。调用方另行明确参数名或引用目标时逐项照用。
2. **以实际资源键派生并绑定其余参数。** 仅对未单独指定的参数采用调用方约定的命名规则；若约定为“资源逻辑 ID + 属性原名”，就以 `Resources` 中该资源的实际键拼接 `DatasourceName`、`InstanceId`、`Type`、`Uri`、`WorkspaceId`、`Config`，不自行缩写、添加分隔符或改用类型名。为每个资源属性建立“属性 → 参数 → `Ref`”对照，再逐个核对；多个 Datasource 并存时尤其要防止混用另一资源的 `InstanceId`、`WorkspaceId`、`Type`、`Uri`、`Config`。
3. **核对类型、默认值、取值限制和元数据。** 按资源 schema 与调用方约束，字符串参数使用 `String`，整数使用 `Number`，对象及列表使用 `Json`；`Config` 是 `Map`，以独立结构化参数传入时使用 `Json`，只承载资源配置信息，仅控制是否创建的开关值交给 `Conditions` 与资源 `Condition`，不要误绑到 `Config`。外部必填输入不能用 `Default` 变成可选。据 [ROS `Parameters` 官方语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，创建栈时未传值且无 `Default` 会报错，`Required` 仅控制前端是否显示必填，不参与参数验证。因此“必填参数”“无默认值”“必须传入”这类措辞描述的是取值语义，落实为省略 `Default`，不是对 `Required` 字段的点名要求；只有调用方明确写出 `Required` 这个字段名（如要求前端必填展示）时才添加。把“必填”措辞读成“必须写 `Required: true`”是须避免的误读：`Required: true` 既不能使参数必填，在“仅使用指定字段”的约束下又属于未经要求的附加字段，交付前须移除。含敏感信息或调用方要求关闭回显时设置 `NoEcho`。`AllowedValues` 与资源属性自身的枚举分属两层：官方把它定义为参数“包含参数允许取值的列表”（据[ROS `Parameters` 官方语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），而 `Type` 的四个引擎值是资源属性上的约束，由资源定义在属性层生效，本身不要求复制到参数（据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)）。仅当调用方为某个输入明确限定可取值，或明确要求把官方枚举作为该参数的可接受范围时，才在该参数上逐项写入一致的 `AllowedValues`；调用方只要求“根据资源定义补齐必填属性”“类型遵循资源定义”时，前者只约束要写哪些属性、后者只约束参数类型映射，都不是参数层取值限制指令。同理，“指定的取值限制用 AllowedValues”这类通用句式只规定已明确给出的限制如何写入字段，本身不新增取值限制，也不授权把资源属性枚举反推为该参数的限制。判断时先在调用方要求中找对该输入的取值限定：没有明确限定，参数定义就只保留类型映射，不要从资源属性枚举反推；仅因资源属性有枚举而添加参数 `AllowedValues`，与擅自添加 `Required` 一样属于未经要求的附加字段，也不要把一个属性的枚举复制到其他参数。调用方要求仅使用指定字段时，除语法必需和明确要求的字段外，不要额外添加 `Description`、`Label`、`Required`、未被要求的 `AllowedValues` 等参数级字段或输出元数据。通用定义见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
4. **沿同一映射核对下游引用。** 输出使用本资源支持的 `Fn::GetAtt`，第一个元素为上述 `Resources` 实际键，不能另用类型名；第二个元素须在返回属性清单内，不能用输入参数或 `Ref` 资源自身代替资源返回值。交付前把资源键、参数前缀、六个属性 `Ref` 和每个输出目标放在同一对照中复核。复用创建资源返回的 `Config` 时，先按同一专题核对 `Map` 输入与 JSON 字符串返回的形态差异及所需转换，不要默认原样直传。可用属性与条件输出要求见[读取数据源返回值与按条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 校验层级

- 云端语法校验：ROS `ValidateTemplate`（`TemplateURL` 传工作目录内的本地模板路径），或环境提供的专用工具 `ros_validate_template`（入参 `template_url`）。二者均支持当前工作目录内的本地文件路径并自动读取内容，避免把大模板正文直接作为参数传递；核对资源类型、必填属性与枚举取值。
- 云端校验不可用时，用 Python（`python3`）的 `json` 模块做离线结构校验，不要假定会话装有 `jq` 等命令行 JSON 工具：模板可解析、资源与参数及输出集合符合要求、必填属性齐全、枚举与长度合规、`Ref` 与 `Fn::GetAtt` 的目标与属性名合法、条件输出与被引用资源使用同一 `Condition`。
- 交付自检按调用方明确要求的字段白名单复核参数与输出：只断言语法必需和调用方点名的字段，不把自行添加的 `Required`、`AllowedValues` 等写成“必须存在”的检查项；核对“必填”时断言参数无 `Default`，不要断言存在 `Required`；多出字段先移除再复核。
- 离线校验通过不等于云端语法校验通过，更不代表部署或运行时健康已验证；交付中如实说明完成的校验层级。
- 经查官方文档与 schema 仍无法确认的字段，在交付中说明未确认，不臆造字段或云端结果。
