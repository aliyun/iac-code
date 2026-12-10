# 复用已有发信域名

回到产品入口：[邮件推送（DirectMail）](knowledge://clouds/aliyun/products/directmail/directmail.md)。

## 何时采用

域名已在控制台、其他资源栈或历史部署中创建，本次只需要读取它的 ID、解析值或验证状态时，用数据源而不是再创建一遍。已知具体域名 ID 用 `DATASOURCE::DirectMail::Domain` 单查；需要先看账号下有哪些域名再决定用哪个，用 `DATASOURCE::DirectMail::Domains` 列表查询。新建域名的流程见[配置并验证发信域名](knowledge://clouds/aliyun/products/directmail/domain-setup.md)。

## 单查：DATASOURCE::DirectMail::Domain

- 必填输入是 `DomainId`（域名 ID），不是 `DomainName`；它不创建域名，目标域名必须已存在（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)）。
- 同栈新建的域名：`"DomainId": {"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}`，既提供取值又建立先创建后查询的隐式依赖。
- 栈外已有域名：`"DomainId": {"Ref": "<域名ID参数名>"}`，ID 由调用方提供，模板无法凭域名名称反查。
- 输出与 `ALIYUN::DirectMail::Domain` 完全一致（18 项，含 `DomainId`、`DomainName` 与各类验证状态），字段语义与分组见[配置并验证发信域名](knowledge://clouds/aliyun/products/directmail/domain-setup.md)。

## 列表：DATASOURCE::DirectMail::Domains

- 资源定义只给出可选 `RefreshOptions`，没有必填输入；不需要任何属性时 `Properties` 可为空对象 `{}`。默认返回范围以官方文档为准（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domains#concept-4e7cbf1)）。
- 需要按名称、状态等条件缩小范围时，先查该资源的官方定义或 ROS `GetResourceType` 确认筛选属性名与取值，再写入；不要用 API/SDK 参数或单查数据源字段推断列表数据源的输入。
- 输出只有 `DomainIds`（域名 ID 列表）与 `Domains`（域名详情列表）两项，都是列表。官方资源页已给出 `Domains` 列表项字段：`Status`、`DomainId`、`DomainName`、`CnameAuthStatus`、`MxAuthStatus`、`SpfAuthStatus`、`IcpStatus`、`CreateTime`；其中 `Status` 标识域名验证与可用状态：`0` 可用（已验证通过）、`1` 不可用（验证未通过）、`2`–`4` 可使用但存在未做 CNAME 或未备案的缺项，完整枚举与取值的完整属性路径以[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domains#concept-4e7cbf1)为准。不能假定列表项字段与单查的 18 项输出逐项相同。
- 列表输出不能代替单查获取域名的详情字段；需要详情时走核对链路：列表取 `DomainIds` → 选定一个 ID 作为单查数据源的 `DomainId` → 用单查输出确认指向同一域名。这只是字段层面的对应关系，不代表云端查询结果已验证。

## 刷新策略决定读到的是不是最新状态

三个数据源都有可选 `RefreshOptions`，`Never` 表示资源栈更新时不刷新该数据源。只在场景需要控制刷新行为时显式写入该属性，不主动补默认值；通过 `Ref` 由参数传入时，调用方给的实参同样必须落在该资源实际的取值集合内。

- 列表数据源 `DATASOURCE::DirectMail::Domains`、`DATASOURCE::DirectMail::Ipfilters`：官方资源页明确取值 `Always`、`Never`，默认 `Never`，`Always` 表示每次更新都刷新（[Domains 定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domains#concept-4e7cbf1)、[Ipfilters 定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-ipfilters#concept-8fe85d8)）。
- 单查数据源 `DATASOURCE::DirectMail::Domain`：随任务提供的 `GetResourceType` 属性摘要给出的 AllowedValues 是 `Always`、`Never`，但描述被截断；官方文档页的取值与默认值未完整核实（[单查定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)）。需要该属性时先用 ROS `GetResourceType` 取目标地域的实际 AllowedValues 与默认值再填，不要把列表数据源的取值直接套过来；仍无法确认时在交付说明中写明未核实范围。
- 域名的验证状态、解析值会随时间变化：若后续资源或输出依赖“最新验证状态”，就要显式选择刷新策略；只做一次性盘点或引用固定 ID 时保留默认即可。

## 易错边界

- 用 `DomainName` 作为单查输入，或让 `DomainId` 指向还没创建的域名。
- 对列表数据源取 `DomainId`，或对单查数据源取 `DomainIds`；单复数对应的是不同资源。
- 在 `Never` 策略下期待资源栈更新后自动拿到新的验证状态。
- 未经核对就把列表数据源的 `RefreshOptions` 取值与默认值套到单查数据源上。
- 直接按 API 返回结构去取 `Domains` 列表项里的字段，未经官方定义核对就写属性路径。
