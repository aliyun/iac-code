# 创建与导入审核业务场景

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::BizType` 的产品选型、字段依赖与易错边界；完整字段、更新能力与官方示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)。

## 何时采用

- 复用已有场景：业务已在使用某个审核场景时，直接沿用其场景名称，不在模板中声明本资源。
- 直接新建：只填必填的 `BizTypeName` 与 `CiteTemplate: false`，不导入行业模板；`CiteTemplate` 是必填布尔值，即使等于服务默认值 `false` 也要显式写入。
- 导入行业模板：`CiteTemplate: true`，且必须同时提供 `IndustryInfo`（行业分类字符串）。分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)；未确认分类时先查该文档，不把摘录写成完整枚举。
- 沿用已有场景配置：`BizTypeImport` 填来源场景名称，创建时导入其配置，但仍会新建一个场景，不是复用旧场景。来源场景同栈声明时，用 `Fn::GetAtt` 引用其 `BizTypeName` 输出以形成隐式依赖；来源在其他栈时，传入已确认的场景名，不重复声明来源资源。

最短局部片段（自定义场景，显式布尔值）：

```json
"Properties": {"BizTypeName": {"Ref": "ScenarioName"}, "CiteTemplate": false}
```

## 字段与依赖

- 属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象；不要按 API/SDK 参数名推断 ROS 层级。
- `BizTypeName` 必填，为不超过 32 个英文字母、数字或下划线的字符串，不支持中文。
- `CiteTemplate: true` 缺 `IndustryInfo` 是导入行业模板模式最常见的校验失败点；取 `false` 时不要强行补填。
- `Description` 为可选描述，由中文、英文、数字、下划线组合，长度与字符规则以官方 schema 为准；仅在业务要求时填写。
- 经参数传入时，`BizTypeName` 用 `String`，`CiteTemplate` 用布尔参数；不要把布尔值写成带引号的字符串。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo`。
- `BizTypeImport` 是输入属性，不在输出列表中；不能对它使用 `Fn::GetAtt`。
- `BizTypeName` 含中文或超过 32 字符，通常是误套 `CallbackName` 规则；两组命名、枚举与输出集合独立，跨资源边界见主入口。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；资料未覆盖的关联字段或版本差异，按主入口查询顺序核对，不虚构依赖。
