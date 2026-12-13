# 创建与导入审核业务场景

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::BizType` 的命名规则、字段联动与配置决策，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)；未列出的属性以 schema 为准。

## 命名与输入清单

- `BizTypeName`（string，必填）：业务场景名称，不超过 32 个字符，仅限英文字母、数字、下划线，不支持中文。含中文或超长通常是误套了 `CallbackName` 的规则（见[回调专题](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)），两组规则不得互套。
- `CiteTemplate`（boolean，必填）：是否导入行业模板配置，服务默认 `false`。必须显式写入布尔值，即使等于默认值也不能省略，也不能用字符串 `"false"` 代替。
- 可选输入：`BizTypeImport`（string，创建时作为导入来源的已有业务场景名称）、`Description`（string，描述，由中文、英文、数字、下划线组合，长度限制以官方 schema 为准）、`IndustryInfo`（string，行业分类，`CiteTemplate: true` 时必填）。仅在用户要求或条件触发时填写，不主动补默认值。

## 选择场景来源

- 复用已有场景：业务已在使用某个审核场景时，直接沿用其场景名称，不在模板中声明本资源。
- 直接新建：只填必填的 `BizTypeName` 与 `CiteTemplate: false`，不导入行业模板。
- 导入行业模板：`CiteTemplate: true`，且必须同时提供 `IndustryInfo`（行业分类字符串），这是官方文档明确的条件必填联动；分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)。取值未确认时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询，不臆造分类。缺 `IndustryInfo` 是该模式最常见的校验失败点；`CiteTemplate: false` 时不要强行补填。
- 沿用已有场景配置：`BizTypeImport` 填来源场景名称，创建时导入其配置，仍会新建一个场景，不是复用旧场景。来源场景在同一模板中声明时，用 `Fn::GetAtt` 引用来源资源的 `BizTypeName` 输出，借助引用建立隐式依赖、保证来源场景先创建；来源在其他栈时，传入已确认的场景名字符串（字面量或 `String` 参数），不要为它重复声明 BizType 资源。

以上为创建时决策；场景创建后的名称、行业模板、行业分类或导入来源调整属变更迁移，判定与保护顺序见[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

最短局部片段（自定义场景，`CiteTemplate` 直接固定而非外部输入时显式写布尔值）：

```json
"Properties": {"BizTypeName": {"Ref": "ScenarioName"}, "CiteTemplate": false}
```

同栈导入时 `BizTypeImport` 可写作 `{"Fn::GetAtt": ["<来源场景逻辑ID>", "BizTypeName"]}`，逻辑 ID 按实际命名替换。

## 参数承载

经参数传入时参数类型必须与属性类型一致：`CiteTemplate` 用 `Boolean` 类型参数，不要用字符串 `"false"`；`BizTypeName`、`BizTypeImport`、`IndustryInfo`、`Description` 用 `String` 参数。

输入取值由外部提供时，保留参数声明与资源属性中的 `Ref` 绑定；业务对取值的限制写在参数的 `AllowedValues` 上（如业务限定 `CiteTemplate` 只允许 `false`），不因取值唯一或等于服务默认值就把字面量写死进 `Properties`。修改既有模板时，把原本经参数承载的输入改写成字面量并删除对应参数，会同时丢失输入声明与既有绑定，属未请求的配置变更，须恢复原样；变更时的保留范围见[变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo`；输出只能取自该列表。
- `BizTypeImport` 是输入属性但不在输出列表中，对它使用 `Fn::GetAtt` 不合法。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；需确认摘要未覆盖的关联字段或版本差异时，先按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查 ROS `GetResourceType` 官方 schema，不虚构依赖。
