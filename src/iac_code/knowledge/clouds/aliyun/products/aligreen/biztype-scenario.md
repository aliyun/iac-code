# 创建与导入审核业务场景

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::BizType` 的配置决策；命名与必填约束见主入口关键约束摘要与[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)。

## 选择场景来源

- 复用已有场景：业务已在使用某个审核场景时，直接沿用其场景名称，不在模板中声明本资源。
- 直接新建：只填必填的 `BizTypeName` 与 `CiteTemplate: false`，不导入行业模板。`CiteTemplate` 必须显式写入布尔值，即使等于服务默认值 `false` 也不能省略。
- 导入行业模板：`CiteTemplate: true`，且必须同时提供 `IndustryInfo`（行业分类字符串），分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)；取值未确认时按主入口的核实顺序查询，不臆造分类。缺 `IndustryInfo` 是该模式最常见的校验失败点；取 `false` 时不要强行补填。
- 沿用已有场景配置：`BizTypeImport` 填来源场景名称，创建时导入其配置，仍会新建一个场景，不是复用旧场景。来源场景在同一模板中声明时，用 `Fn::GetAtt` 引用来源资源的 `BizTypeName` 输出，借助引用建立隐式依赖、保证来源场景先创建；来源在其他栈时，传入已确认的场景名字符串（字面量或 `String` 参数），不要为它重复声明 BizType 资源。

最短局部片段（自定义场景，显式布尔值）：

```json
"Properties": {"BizTypeName": {"Ref": "ScenarioName"}, "CiteTemplate": false}
```

同栈导入时 `BizTypeImport` 可写作 `{"Fn::GetAtt": ["<来源场景逻辑ID>", "BizTypeName"]}`，逻辑 ID 按实际命名替换。

## 属性与参数承载

- 经参数传入时参数类型必须与属性类型一致：`CiteTemplate` 用 `Boolean` 类型参数，不要用字符串 `"false"`；`BizTypeName` 用 `String` 参数。
- `Description` 为可选描述，由中文、英文、数字、下划线组合，长度限制以官方 schema 为准；仅在用户要求时填写，不主动补默认值。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo`；输出只能取自该列表。
- 对 `BizTypeImport` 使用 `Fn::GetAtt` 不合法：它是输入属性，不在输出列表中。
- `BizTypeName` 含中文或超长，通常是误套了 `CallbackName` 的命名规则；两组规则见主入口约束摘要与[回调专题](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)，不得互套。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；需确认摘要未覆盖的关联字段或版本差异时，先查 ROS `GetResourceType` 官方 schema，不虚构依赖。
