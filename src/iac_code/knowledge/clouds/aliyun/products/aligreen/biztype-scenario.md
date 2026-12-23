# 创建与导入审核业务场景

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::BizType` 的产品选型、字段依赖、已建场景变更、输出引用与配置排障；完整字段、更新能力与官方示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)。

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

涉及名称、模板开关、行业分类或导入来源任一项时，不按原地更新设计。官方属性表只标注是否允许更新，未证明栈更新会替换（重建）资源，也未证明会自动迁移原场景配置，不能承诺直接改属性即可完成切换。替换与迁移行为属官方未覆盖的缺口，确需确认时查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)与 ROS `GetResourceType`；资料不足则标为待核实。确需切换选型时，回到「何时采用」重新评估新建或导入路径：走新建路径的，业务侧改用新场景名，下游通过 `Fn::GetAtt` 引用 `BizTypeName` 的，同步核对引用目标；引用切换与旧场景处置需自行安排，不是产品自动行为。变更后的输出回读核对见「输出与引用排障」。

## 字段与依赖

- 属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象；不要按 API/SDK 参数名推断 ROS 层级。
- `BizTypeName` 必填，为不超过 32 个英文字母、数字或下划线的字符串，不支持中文。
- `CiteTemplate` 必填布尔值；`true` 缺 `IndustryInfo` 是导入行业模板模式最常见的校验失败点，取 `false` 时不要强行补填。
- `BizTypeImport` 为来源场景名称字符串，仅在创建时导入配置。
- `Description` 为可选描述，由中文、英文、数字、下划线组合，长度与字符规则以官方 schema 为准；仅在业务要求时填写。
- 经参数传入时，`BizTypeName` 对应 `String`，`CiteTemplate` 对应 `Boolean`；布尔取值与 `AllowedValues` 使用布尔字面量，不用字符串承载。两个必填属性分别取值，不能用一个参数承载两个属性，也不能把名称输入接到模板开关。
- 是否参数化取决于调用方是否干预该属性，而非允许取值的个数：调用方为必填属性指定了取值、取值范围或「只允许某一取值」，它就是受约束的外部输入，哪怕只允许一个值，也要声明对应类型的独立参数承载，取值限制写进该参数的 `AllowedValues`，`Properties` 逐项用 `Ref` 绑定，不写死成模板常量；只有模板自行定值、调用方既不传值也无取值限制时，才在属性中直接写字面量。
- 参数定义只承载调用方明确指定的字段（类型、`AllowedValues` 等）。`BizTypeName` 的字符与长度限制、`CiteTemplate` 的布尔语义是资源属性约束，判据见本页字段说明与[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)；不要把这些属性约束顺手抄成参数的 `Description`、`Label` 等调用方未要求的元数据，取值约束用属性取值与 `AllowedValues` 表达，不靠参数描述文字。
- 必填性由「不写 `Default`」表达：创建栈时未传值且无默认值，ROS 会报错；参数字段 `Required` 只影响控制台前端是否显示必填，不参与参数校验。不要为表达必填额外添加 `Required`，也不能靠它把带默认值的参数变成必填（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 输出与引用排障

适用于同栈下游资源、模板 `Outputs` 或跨栈传值需引用审核业务场景信息，以及创建、变更后核实配置或排查引用与参数错误。能否被引用只以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype) 的「返回值 `Fn::GetAtt`」小节为准，本页已按该小节转录下列四项输出，据此即可判断，不必为同一结论再检索文档；官方「属性」表列的是创建输入，与输出不是同一集合。

- 可用输出仅四项：`BizTypeName`（场景名称）、`Description`（描述信息）、`CiteTemplate`（是否引入行业模板配置）、`IndustryInfo`（行业分类）。按引用意图选属性：场景名一律读 `BizTypeName`，形如 `{"Fn::GetAtt": ["<场景资源的逻辑 ID>", "BizTypeName"]}`；模板开关读 `CiteTemplate`，行业分类读 `IndustryInfo`，描述读 `Description`。同栈下游属性与模板 `Outputs` 用同一写法。
- `BizTypeImport` 只是创建输入（来源场景名称），不在输出集合，不能作为 `Fn::GetAtt` 目标，填了也读不到同名返回值；需要来源场景名时读来源资源的 `BizTypeName` 输出或沿用调用方提供的已确认名称（见「何时采用」）。输出集合没有场景 ID 类属性，不要臆造 `BizTypeId` 等未列输出，也不能套用 `ALIYUN::Aligreen::Callback` 的 `CallbackId`。把创建输入或未列属性写成 `Fn::GetAtt` 目标会解析失败、模板无法部署；未列属性一律按不可输出处理，确需确认查官方 schema 与 ROS `GetResourceType`。
- 官方资料未说明本资源 `Ref` 的返回语义，需要名称时不要用 `Ref` 指向资源自身替代 `BizTypeName` 输出。
- 跨栈传值：创建栈在 `Outputs` 导出所需输出（如 `BizTypeName`），消费栈以输入参数接收已确认取值；不对未在本栈声明的资源用 `Fn::GetAtt`，也不为取输出重复声明本资源——它是创建类型，重复声明会新建场景而非读取旧场景。
- 创建或变更后核实配置：用 `Fn::GetAtt` 回读 `CiteTemplate` 与 `IndustryInfo`，核对模板开关与行业分类是否按预期生效（`CiteTemplate` 为 `true` 时应同时读到所选 `IndustryInfo`）；仅改描述的读 `Description`。模板校验通过只代表语法与取值合法，不等于配置已核实；回读不符时回查「何时采用」「字段与依赖」的取值与绑定，不要改输出表达式掩盖。官方未说明输出能否反映栈外带外修改，涉及带外变更以控制台或官方 API 核实。
- 输出或类型类报错：先核目标是否在四项之内，再按引用意图选属性，最后查是否误借另一资源的输出；并分清创建类型与只读查询的返回属性。现有官方资料未列出 BizType 的只读查询类型，栈外既有场景不能靠本资源输出读取；确需查询类型先查官方 ROS 资源目录确认类型与返回属性，不要把创建类型的输出集合当作查询返回值。
- 输入参数或绑定类报错：逐个资源对照「字段与依赖」核对调用方明确指定的绑定是否逐项对应、其余参数是否沿用既有命名与类型、下游引用是否指向正确属性，再查是否误用另一资源的输入，以及参数定义是否多出调用方未指定的字段（如自行补写的 `Description`）。`BizTypeName` 含中文或超过 32 字符即不合法（本资源名称只接受英文、数字、下划线且不超过 32 字符），不要套用其他资源名称字段的规则；跨资源边界见主入口。
- 本资源属性不含指向 `ALIYUN::Aligreen::Callback` 的字段；资料未覆盖的关联字段或版本差异以官方资源 schema 为准，不虚构依赖。


## 补充说明

新建场景时业务既要求沿用已有场景配置、又要求引入行业模板配置（`BizTypeImport` 与 `CiteTemplate: true` 同时设置）时，两者是并列的来源输入而非二选一，三项输入逐项核对、缺一不可：

1. **显式布尔开关**：`CiteTemplate` 仍须显式写布尔 `true`。它是必填属性，`BizTypeImport` 只是可选的已有场景导入来源，不替代这个开关；只填导入来源不等于引入行业模板，也不能因已填导入来源就省略开关或任其取默认值 `false`。

2. **行业分类仍必填**：官方 schema 明确 `CiteTemplate: true` 时必须传入 `IndustryInfo`，该条件必填不因已填导入来源而放宽；漏填行业分类是该组合最常见的校验失败点。分类取值见 [CreateBizType API 文档](https://help.aliyun.com/document_detail/210982.html)，未确认时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询，不臆造分类。

3. **导入来源填已确认场景名**：`BizTypeImport` 填已确认存在的来源场景名称——同栈来源用 `Fn::GetAtt` 取来源资源的 `BizTypeName` 输出，跨栈传入已确认的名称字符串，不凭印象填名，也不为来源重复声明 BizType 资源。

**叠加生效顺序未证实**：官方资源 schema 与 CreateBizType API 只分别说明这两个输入，未给出同时设置时的叠加顺序或覆盖关系。不宣称该组合必然成功，也不宣称行业模板覆盖导入配置或导入配置覆盖行业模板；部署前按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证 ROS `GetResourceType` 与官方完整定义，核实前保留为未确认项。

输入取值由外部提供时，保留参数声明与资源属性中的 `Ref` 绑定；业务对取值的限制写在参数的 `AllowedValues` 上（如业务限定 `CiteTemplate` 只允许 `false`）；`Boolean` 参数的 `AllowedValues` 直接写布尔字面量（如 `[false]`），不要写成字符串 `["false"]`。不因取值唯一或等于服务默认值就把字面量写死进 `Properties`。修改既有模板时，把原本经参数承载的输入改写成字面量并删除对应参数，会同时丢失输入声明与既有绑定，属未请求的配置变更，须恢复原样；变更时的保留范围见[变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。


- [回调专题](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)
