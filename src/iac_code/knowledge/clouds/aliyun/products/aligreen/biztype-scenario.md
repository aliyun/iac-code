# 创建与导入审核业务场景

`ALIYUN::Aligreen::BizType` 用于配置审核场景，字段与示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)。

## 何时采用

- 复用已有场景：业务已在使用某个审核场景时，直接沿用其场景名称，不在模板中声明本资源。
- 直接新建：只填必填的 `BizTypeName` 与 `CiteTemplate`（不引入行业模板时取 `false`）；`CiteTemplate` 是必填布尔值，即使等于服务默认值 `false` 也要显式提供，取值来源的判据见「字段与依赖」。
- 导入行业模板：`CiteTemplate: true`，且必须同时提供 `IndustryInfo`（行业分类字符串）。分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)；未确认分类时先查该文档，不把摘录写成完整枚举。
- 沿用已有场景配置：`BizTypeImport` 填来源场景名称，创建时导入其配置，但仍会新建一个场景，不是复用旧场景。来源场景同栈声明时，用 `Fn::GetAtt` 引用其 `BizTypeName` 输出以形成隐式依赖；来源在其他栈时，传入已确认的场景名，不重复声明来源资源。

## 已建场景的变更判断

仅 `Description` 可原地更新（[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。改名、切换行业模板、调整分类或更换导入来源时，新建场景并切换调用方。

替换与迁移行为需查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)和 ROS `GetResourceType`。变更前对照[场景变更与迁移](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)核对引用和旧场景保护。

## 字段与依赖

- 属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象；不要按 API/SDK 参数名推断 ROS 层级。
- `BizTypeName` 必填，为不超过 32 个英文字母、数字或下划线的字符串，不支持中文。
- `CiteTemplate` 必填布尔值；`true` 缺 `IndustryInfo` 是导入行业模板模式最常见的校验失败点，取 `false` 时不要强行补填。
- `BizTypeImport` 为来源场景名称字符串，仅在创建时导入配置。
- `Description` 为可选描述，由中文、英文、数字、下划线组合，长度与字符规则以官方 schema 为准；仅在业务要求时填写。
- 经参数传入时，`BizTypeName` 对应 `String`，`CiteTemplate` 对应 `Boolean`；布尔取值与 `AllowedValues` 使用布尔字面量，不用字符串承载。两个必填属性分别取值，不能用一个参数承载两个属性，也不能把名称输入接到模板开关。
- 调用方限定取值时，独立声明参数，通过 `AllowedValues` 限制取值并用 `Ref` 绑定。仅允许一个值时也保留参数。模板自行定值时才直接写字面量。
- 只写调用方明确要求的字段。[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)中的名称和布尔约束作用于资源属性，避免复制到 `Description`、`Label` 等参数元数据。
- 必填性由「不写 `Default`」表达：创建栈时未传值且无默认值，ROS 会报错；参数字段 `Required` 只影响控制台前端是否显示必填，不参与参数校验。不要为表达必填额外添加 `Required`，也不能靠它把带默认值的参数变成必填（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 输出与引用排障

同栈引用和 `Outputs` 按[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)的 `Fn::GetAtt` 清单取值。

- 场景名用 `{"Fn::GetAtt": ["<场景资源的逻辑 ID>", "BizTypeName"]}`。其他输出为 `Description`、`CiteTemplate`、`IndustryInfo`。
- `BizTypeImport` 仅作输入。来源名取来源资源的 `BizTypeName` 或已确认名称。没有 `BizTypeId` 或 `CallbackId` 输出。
- 官方资料未说明本资源 `Ref` 的返回语义，需要名称时不要用 `Ref` 指向资源自身替代 `BizTypeName` 输出。
- 跨栈传值：创建栈在 `Outputs` 导出所需输出（如 `BizTypeName`），消费栈以输入参数接收已确认取值；不对未在本栈声明的资源用 `Fn::GetAtt`，也不为取输出重复声明本资源——它是创建类型，重复声明会新建场景而非读取旧场景。
- 创建或变更后核实配置：用 `Fn::GetAtt` 回读 `CiteTemplate` 与 `IndustryInfo`，核对模板开关与行业分类是否按预期生效（`CiteTemplate` 为 `true` 时应同时读到所选 `IndustryInfo`）；仅改描述的读 `Description`。模板校验通过只代表语法与取值合法，不等于配置已核实；回读不符时回查「何时采用」「字段与依赖」的取值与绑定，不要改输出表达式掩盖。官方未说明输出能否反映栈外带外修改，涉及带外变更以控制台或官方 API 核实。
- 输出或类型类报错：先核目标是否在四项之内，再按引用意图选属性，最后查是否误借另一资源的输出；并分清创建类型与只读查询的返回属性。现有官方资料未列出 BizType 的只读查询类型，栈外既有场景不能靠本资源输出读取；确需查询类型先查官方 ROS 资源目录确认类型与返回属性，不要把创建类型的输出集合当作查询返回值。
- 绑定报错时核对参数名、类型、目标属性和下游引用，检查是否混用其他资源的规则或添加了未指定的参数字段。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；资料未覆盖的关联字段或版本差异以官方资源 schema 为准，不虚构依赖。

## 同时导入场景配置与行业模板

同时指定两类来源时，逐项核对以下三个输入：

1. `CiteTemplate` 显式写布尔值 `true`。

2. `IndustryInfo` 必填，分类见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)，未确认时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询。

3. `BizTypeImport` 填已确认的来源场景名。

部署前按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)核实叠加顺序与覆盖关系，官方资源 schema 和 CreateBizType API 暂未说明组合行为。

例如只允许 `CiteTemplate` 为 `false` 时，布尔参数的 `AllowedValues` 写 `[false]`，保留原参数声明与 `Ref`。变更范围见[变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

- [回调专题](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)
