# 创建与导入审核业务场景

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::BizType` 的命名规则、字段联动与配置决策，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)；未列出的属性以 schema 为准。

## 命名与输入清单

- `BizTypeName`（string，必填）：业务场景名称，不超过 32 个字符，仅限英文字母、数字、下划线，不支持中文。含中文或超长通常是误套了 `CallbackName` 的规则（见[回调专题](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)），两组规则不得互套。
- `CiteTemplate`（boolean，必填）：是否引入行业模板配置，服务默认 `false`。必须显式写入布尔值，即使等于默认值也不能省略，也不能用字符串 `"false"` 代替。
- 可选输入：`BizTypeImport`（string，创建时作为导入来源的已有业务场景名称）、`Description`（string，描述，由中文、英文、数字、下划线组合，长度限制以官方 schema 为准）、`IndustryInfo`（string，行业分类，`CiteTemplate: true` 时必填）。仅在用户要求或条件触发时填写，不主动补默认值。

## 选择场景来源

- 复用已有场景：业务已在使用某个审核场景时，直接沿用其场景名称，不在模板中声明本资源。
- 直接新建：只填必填的 `BizTypeName` 与 `CiteTemplate: false`，不引入行业模板配置。
- 引入行业模板：`CiteTemplate: true`，且必须同时提供 `IndustryInfo`（行业分类字符串），这是官方文档明确的条件必填联动；分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)。取值未确认时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询，不臆造分类。缺 `IndustryInfo` 是该模式最常见的校验失败点；`CiteTemplate: false` 时不要强行补填。
- 沿用已有场景配置：`BizTypeImport` 填来源场景名称，创建时导入其配置，仍会新建一个场景，不是复用旧场景。来源场景在同一模板中声明时，用 `Fn::GetAtt` 引用来源资源的 `BizTypeName` 输出，借助引用建立隐式依赖、保证来源场景先创建；来源在其他栈时，传入已确认的场景名字符串（字面量或 `String` 参数），不要为它重复声明 BizType 资源。

「引入行业模板」与「沿用已有场景配置」不是互斥选项，业务可同时要求两者，组合输入的三项核对见下节「同时导入已有场景配置并引入行业模板」。

以上为创建时决策；场景创建后的名称、行业模板、行业分类或导入来源调整属变更迁移，判定与保护顺序见[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

最短局部片段（自定义场景，`CiteTemplate` 直接固定而非外部输入时显式写布尔值）：

```json
"Properties": {"BizTypeName": {"Ref": "ScenarioName"}, "CiteTemplate": false}
```

同栈导入时 `BizTypeImport` 可写作 `{"Fn::GetAtt": ["<来源场景逻辑ID>", "BizTypeName"]}`，逻辑 ID 按实际命名替换。

## 同时导入已有场景配置并引入行业模板

新建场景时业务既要求沿用已有场景配置、又要求引入行业模板配置（`BizTypeImport` 与 `CiteTemplate: true` 同时设置）时，两者是并列的来源输入而非二选一，三项输入逐项核对、缺一不可：

1. **显式布尔开关**：`CiteTemplate` 仍须显式写布尔 `true`。它是必填属性，`BizTypeImport` 只是可选的已有场景导入来源，不替代这个开关；只填导入来源不等于引入行业模板，也不能因已填导入来源就省略开关或任其取默认值 `false`。
2. **行业分类仍必填**：官方 schema 明确 `CiteTemplate: true` 时必须传入 `IndustryInfo`，该条件必填不因已填导入来源而放宽；漏填行业分类是该组合最常见的校验失败点。分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)，未确认时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询，不臆造分类。
3. **导入来源填已确认场景名**：`BizTypeImport` 填已确认存在的来源场景名称——同栈来源用 `Fn::GetAtt` 取来源资源的 `BizTypeName` 输出，跨栈传入已确认的名称字符串，不凭印象填名，也不为来源重复声明 BizType 资源。

三项同时写入 `Properties` 的最短局部片段（取值承载方式见「参数承载」）：

```json
"Properties": {"BizTypeName": {"Ref": "<场景名参数>"}, "CiteTemplate": true, "IndustryInfo": {"Ref": "<行业分类参数>"}, "BizTypeImport": {"Ref": "<来源场景名参数>"}}
```

**叠加生效顺序未证实**：官方资源 schema 与 CreateBizType API 只分别说明这两个输入，未给出同时设置时的叠加顺序或覆盖关系。不宣称该组合必然成功，也不宣称行业模板覆盖导入配置或导入配置覆盖行业模板；部署前按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证 ROS `GetResourceType` 与官方完整定义，核实前保留为未确认项。

## 参数承载

经参数传入时参数类型必须与属性类型一致：`CiteTemplate` 用 `Boolean` 类型参数，不要用字符串 `"false"`；`BizTypeName`、`BizTypeImport`、`IndustryInfo`、`Description` 用 `String` 参数。

必填输入靠无默认值生效：`BizTypeName`、`CiteTemplate` 是 schema 标记的必填属性，经外部参数承载时对应参数不要设置 `Default`；调用方未传值且参数无默认值时 ROS 会报错。参数上的 `Required` 字段仅影响控制台前端表单的必填展示，官方明确其「并不影响参数的验证」，不能靠它保证必填，也不必为表达必填而补写该字段。可选属性（`BizTypeImport`、`Description`，以及 `CiteTemplate: false` 时的 `IndustryInfo`）不随这两个必填属性连带强制；是否提供仍按业务请求与条件联动判断，不主动补默认值。依据 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

输入取值由外部提供时，保留参数声明与资源属性中的 `Ref` 绑定；业务对取值的限制写在参数的 `AllowedValues` 上（如业务限定 `CiteTemplate` 只允许 `false`）；`Boolean` 参数的 `AllowedValues` 直接写布尔字面量（如 `[false]`），不要写成字符串 `["false"]`。不因取值唯一或等于服务默认值就把字面量写死进 `Properties`。修改既有模板时，把原本经参数承载的输入改写成字面量并删除对应参数，会同时丢失输入声明与既有绑定，属未请求的配置变更，须恢复原样；变更时的保留范围见[变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo`；输出只能取自该列表。
- `BizTypeImport` 是输入属性但不在输出列表中，对它使用 `Fn::GetAtt` 不合法。
- 组合请求下已填 `BizTypeImport` 就省略 `CiteTemplate`、漏填 `IndustryInfo`，或把导入旧配置当作已引入行业模板；三项核对与未证实的叠加顺序见上文「同时导入已有场景配置并引入行业模板」。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；需确认摘要未覆盖的关联字段或版本差异时，先按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查 ROS `GetResourceType` 官方 schema，不虚构依赖。
