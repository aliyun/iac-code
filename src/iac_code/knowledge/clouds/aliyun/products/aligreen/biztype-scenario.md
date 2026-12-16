# 创建与导入审核业务场景

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::BizType` 的产品选型、字段依赖、已建场景变更与易错边界；完整字段、更新能力与官方示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)。

## 何时采用

- 复用已有场景：业务已在使用某个审核场景时，直接沿用其场景名称，不在模板中声明本资源。
- 直接新建：只填必填的 `BizTypeName` 与 `CiteTemplate`（不引入行业模板时取 `false`）；`CiteTemplate` 是必填布尔值，即使等于服务默认值 `false` 也要显式提供，取值来源的判据见「字段与依赖」。
- 导入行业模板：`CiteTemplate: true`，且必须同时提供 `IndustryInfo`（行业分类字符串）。分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)；未确认分类时先查该文档，不把摘录写成完整枚举。
- 沿用已有场景配置：`BizTypeImport` 填来源场景名称，创建时导入其配置，但仍会新建一个场景，不是复用旧场景。来源场景同栈声明时，用 `Fn::GetAtt` 引用其 `BizTypeName` 输出以形成隐式依赖；来源在其他栈时，传入已确认的场景名，不重复声明来源资源。

## 已建场景的变更判断

适用于场景已创建、之后要改名、切换行业模板、调整行业分类或更换导入来源的情形。五项属性中只有 `Description` 允许更新，`BizTypeName`、`CiteTemplate`、`IndustryInfo`、`BizTypeImport` 四项均不可更新。先判断本次是否仅修改描述，再决定变更路径；逐项依据[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)的“允许更新”列：

- `Description`：允许更新。仅改描述时属于官方允许更新的属性范围，不改变审核策略选型。
- `BizTypeName`：不允许更新，改名不能靠改属性原地完成。
- `CiteTemplate`：不允许更新，不能靠改属性在已建场景上开关行业模板；由自定义切到引入行业模板还须同时提供 `IndustryInfo`，两项都不可原地修改。
- `IndustryInfo`：不允许更新，行业分类调整不按原地更新设计。
- `BizTypeImport`：不允许更新，导入只发生在创建时，改该属性不是对已建场景重新导入。

涉及名称、模板开关、行业分类或导入来源任一项时，不按原地更新设计。官方属性表只标注是否允许更新，未证明栈更新会替换（重建）资源，也未证明会自动迁移原场景配置，不能承诺直接改属性即可完成切换。替换与迁移行为属官方未覆盖的缺口，确需确认时查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)与 ROS `GetResourceType`；资料不足则标为待核实。确需切换选型时，回到「何时采用」重新评估新建或导入路径：走新建路径的，业务侧改用新场景名，下游通过 `Fn::GetAtt` 引用 `BizTypeName` 的，同步核对引用目标；引用切换与旧场景处置需自行安排，不是产品自动行为。

## 字段与依赖

- 属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象；不要按 API/SDK 参数名推断 ROS 层级。
- `BizTypeName` 必填，为不超过 32 个英文字母、数字或下划线的字符串，不支持中文。
- `CiteTemplate` 必填布尔值；`true` 缺 `IndustryInfo` 是导入行业模板模式最常见的校验失败点，取 `false` 时不要强行补填。
- `BizTypeImport` 为来源场景名称字符串，仅在创建时导入配置。
- `Description` 为可选描述，由中文、英文、数字、下划线组合，长度与字符规则以官方 schema 为准；仅在业务要求时填写。
- 经参数传入时，`BizTypeName` 对应 `String`，`CiteTemplate` 对应 `Boolean`；布尔取值与 `AllowedValues` 使用布尔字面量，不用字符串承载。两个必填属性分别取值，不能用一个参数承载两个属性，也不能把名称输入接到模板开关。
- 是否参数化取决于调用方是否干预该属性，而非允许取值的个数：调用方为必填属性指定了取值、取值范围或「只允许某一取值」，它就是受约束的外部输入，哪怕只允许一个值，也要声明对应类型的独立参数承载，取值限制写进该参数的 `AllowedValues`，`Properties` 逐项用 `Ref` 绑定，不写死成模板常量；只有模板自行定值、调用方既不传值也无取值限制时，才在属性中直接写字面量。
- 必填性由「不写 `Default`」表达：创建栈时未传值且无默认值，ROS 会报错；参数字段 `Required` 只影响控制台前端是否显示必填，不参与参数校验。不要为表达必填额外添加 `Required`，也不能靠它把带默认值的参数变成必填（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo`。下游需要场景名称时用 `Fn::GetAtt` 读取 `BizTypeName`；本资源输出集合没有 ID 类属性，不能套用 `ALIYUN::Aligreen::Callback` 的 `CallbackId`。
- 官方资料未说明本资源 `Ref` 的返回语义，需要名称时不要用 `Ref` 指向资源自身替代 `BizTypeName` 输出。
- `BizTypeImport` 是输入属性，不在输出列表中；不能对它使用 `Fn::GetAtt`。
- `BizTypeName` 含中文或超过 32 字符，通常是误套 `CallbackName` 规则；两组命名、枚举与输出集合独立，跨资源边界见主入口。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；资料未覆盖的关联字段或版本差异以官方资源 schema 为准，不虚构依赖。
