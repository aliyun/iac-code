# 创建后端签名

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::Signature` 用于在 ROS 栈中创建后端签名（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)）。它承担“创建签名对象并交付名称、Key、Secret 取值”这一动作：不是网关实例、日志配置、流控绑定或只读数据源；官方资源正文也未把“把签名绑定到 API”列为它的职责，创建签名成功不等于签名已绑定到 API。本页覆盖创建侧的选用、配置自检、更新与输出边界及常见排查；完整属性定义与可运行 YAML/JSON 示例见官方资源文档，不在本页粘贴模板。

## 何时采用

- **采用**：ROS 栈需要新建或维护后端签名，且能同时给出名称、Key 与 Secret 的合法值时，声明 `Type: ALIYUN::ApiGateway::Signature`。
- **不是只读查询**：本类型不带 `DATASOURCE` 前缀，会在资源栈中创建签名；调用方明确要求栈“新建或配置”时，不能改成数据源，也不能用实例、日志配置或流控绑定资源替代。
- **不是绑定动作**：创建签名只生成签名对象；要让它作用到 API，还需另外声明 `ALIYUN::ApiGateway::SignatureBinding`（见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)）。不要把“创建成功”“栈更新成功”或输出 `SignatureId` 当作已绑定证据。插件与 API 的绑定另有 `ALIYUN::ApiGateway::PluginAttachment`（见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)），不能替代后端签名绑定。
- **复用栈外签名**：官方摘录未提供签名对应的只读查询类型，本页不作断言；迁移绑定配置时复用既有 `SignatureId` 并单独声明 `ALIYUN::ApiGateway::SignatureBinding`，不要为纳管绑定而重建签名或轮换 Key/Secret。只为把既有签名绑定到 API 时不必新建签名资源；确需读取或接管既有签名对象本身时，先经官方资源目录确认可用入口。绑定输入、分组与环境核对及既有关系保护见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)。
- **不要套用实例结论**：官方正文未说明本类型适用于传统 API 网关、云原生 API 网关或 AI 网关中的哪一类，也未说明创建签名是否依赖实例、分组或 API、是否受传统版退市影响、名称或取值是否云端唯一；需要这些事实时经[产品指南](https://help.aliyun.com/zh/api-gateway/)或官方资源文档核实，不要据类型名、属性名或实例资源结论推断。

## 条件化新建与复用的一致性

同一模板要在“新建后端签名”与“复用既有签名”之间按条件切换，并交付签名绑定时，先区分“模式选择”与“交付开关”，再逐分支核对引用。官方资源正文说明 `ALIYUN::ApiGateway::Signature` 的属性、更新标志与 `SignatureId` 输出，未说明云端绑定生效条件（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)）；本节只做模板级一致性核验，不把提交结果当生效证据。

- **新建分支**：仅在“新建”条件为真时提交 `ALIYUN::ApiGateway::Signature`；`SignatureName`、`SignatureKey`、`SignatureSecret` 三项必填逐项存在，并按“创建前自检”核对长度、首字符与字符集。`SignatureName` 不允许更新，新建时按长期名称规划。
- **复用分支**：不提交新建签名；`SignatureId` 沿用既有签名 ID，不 `Ref` 或 `Fn::GetAtt` 本次未创建、被条件跳过的 `Signature`。不要为了让引用可解析而在复用分支仍提交新建签名；若用 `Fn::If` 在新建输出与既有 ID 间切换，逐分支展开核对。
- **绑定与输出同条件**：`ALIYUN::ApiGateway::SignatureBinding` 与需要交付的输出须在目标交付场景为真；新建分支的绑定 `SignatureId` 引用本次签名资源，复用分支的绑定与输出来自既有 ID。不要让绑定提交而签名创建被跳过，也不要让输出引用本次未创建的资源。
- **逐项回读条件与引用**：不凭条件名判断，逐项回读 `Conditions` 的函数、引用与操作数顺序；模式条件与交付条件可以是两个既有条件，不强行合并，也不新造条件。调用方给定的条件名、输出名、逻辑 ID、参数命名与引用写法原样沿用。
- **生效证据边界**：取得 `SignatureId`、输出回显、签名创建成功或资源栈成功只说明对应条件下的模板对象交付，不证明 API 已绑定或云端已生效。绑定输入、复用保护与无输出边界见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)。

## 创建前自检

以下约束按官方资源正文核实（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signature)）：

- **`SignatureKey`**：String、必填、允许更新。长度 6~20 个字符，以英文字母开头，可包含英文字母、数字和下划线 `_`；数字开头、包含连字符 `-` 或其他未列出字符都不符合约束。
- **`SignatureName`**：String、必填、**不允许更新**。长度 4~50 个字符，以英文字母或中文字符开头，可包含英文字母、中文字符、数字和下划线 `_`；少于 4 个字符、以数字或符号开头都不符合约束。
- **`SignatureSecret`**：String、必填、允许更新。长度 6~30 个字符，以英文字母开头，可包含英文字母、数字、下划线 `_` 及特殊字符 `@`、`#`、`!`、`*`；不要把其他凭据生成器的字符集直接当成可用字符集。

必填与取值逐项检查：

- 三项缺任一项即不满足必填约束，模板不合法；不能用实例、数据源、日志配置或流控绑定字段替代，也不能用空字符串或互相引用掩盖缺项。
- 三项均为 String：对应模板参数没有特殊结构要求时用 `String`，不要因凭据敏感改成 `Json`。
- 常见不合法习惯：`SignatureKey` 以数字开头或含连字符、`SignatureName` 少于 4 个字符、`SignatureSecret` 使用未列出的特殊字符。这些是高频错误示例，仍要逐项核对长度、首字符和字符集；Key 与 Secret 的规则不同，不能互相套用。
- Secret 属于凭据类取值：取值由调用方提供并按其参数约束传递；不要在知识页、示例或交付说明中回显真实 Secret，也不要把输入属性当成资源输出。
- 这些约束是属性取值合法性规则，不是自动为模板参数添加 `AllowedValues` 的依据；参数元数据按调用方明确要求处理。

## 更新与输出边界

- **名称不允许更新**：后续要调整签名名称时，不能在栈更新中直接修改本资源的 `SignatureName` 后提交。官方未说明改名替代路径或替换/迁移语义，处置前先按调用方要求评估新建签名并切换引用，并经官方资源文档与操作文档核实，不要假设更新会触发替换并自动改名。
- **Key 与 Secret 允许更新**：计划随栈轮换密钥时，可提交新的 `SignatureKey`/`SignatureSecret` 值，但新值仍须满足创建前自检；允许更新不放宽取值校验。
- **替换语义未知**：官方未说明 Key/Secret 更新是原地生效还是触发替换，也未说明对既有签名 ID、绑定关系或调用方的影响；不要用“允许更新”推断原地更新，也不要据此推断 `SignatureId` 不变。
- **输出仅 `SignatureId`**：`Fn::GetAtt` 只返回 `SignatureId`（后端签名 ID），合法写法形如 `{"Fn::GetAtt": ["<签名逻辑ID>", "SignatureId"]}`；第一元素是调用方给定的签名资源逻辑 ID，不是类型名段 `Signature`。`SignatureKey`、`SignatureName`、`SignatureSecret` 或绑定状态都不是本资源输出；需要向下游传递名称或密钥时引用模板输入或调用方明确指定的来源，不要臆造输出属性。调用方明确要求输出直接 `Ref` 签名资源逻辑 ID 时，按其指定写法原样保留。
- **`SignatureId` 不是绑定状态**：实例、数据源、日志配置与流控绑定各有自己的输出集合；出现类型或输出错误时，先确认目标资源是 `ALIYUN::ApiGateway::Signature` 且第二元素为 `SignatureId`，再按对应资源核对合法输出集，不要跨资源取属性。

## 排查顺序

出现输入参数、取值、更新或输出问题时，先离线逐项核对，再考虑云端语义：

1. **职责**：确认模板存在独立的 `ALIYUN::ApiGateway::Signature` 资源，`Type` 写完整类型名且未被条件跳过；只检查实例、日志或流控资源不能证明签名已交付，也不要把签名创建当成绑定完成。
2. **输入**：逐项回读三个必填属性的 `Ref` 与参数名，先确认没有误用交付开关、另一资源字段或另一资源的输入，再核对参数名与调用方命名约束；三项签名属性均为 String，对应入参 `Type` 用 `String`。出现输入参数问题时，逐个资源核对调用方的明确绑定、其余参数的命名规则和下游引用，检查是否误用另一资源的输入。
3. **取值**：按“创建前自检”逐项核对长度、首字符、字符集与必填状态；名称不得短于 4 个字符，Key 不得数字开头或含连字符，Secret 特殊字符仅限官方列出的 `@`、`#`、`!`、`*`。
4. **更新**：先确认改动字段是否允许更新；名称改动按官方更新标志判为不可行，Key/Secret 轮换先确认新值合法，替换语义未经官方说明不推断。
5. **输出**：只从本资源取 `SignatureId`；需要实例、日志或流控输出时按对应资源的合法输出集读取。出现类型或输出错误时，分别核对创建资源与只读查询各自支持的返回属性，本资源不是数据源。
6. **绑定**：模板只声明本资源时，最多证明创建签名及输出 ID；若问题是 API 未启用签名，先区分创建动作与绑定动作，再按[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)核对独立绑定声明与既有签名复用。同一模板含新建/复用分支时，先回读各资源与输出的 `Condition` 及 `SignatureId` 来源，不凭创建成功推断。

调用方给出逻辑 ID、参数命名或引用写法约束时的通用逐项核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。本页是官方正文摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源文档。
