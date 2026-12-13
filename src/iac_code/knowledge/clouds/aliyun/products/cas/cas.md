# SSL 证书（CAS）

阿里云 SSL 证书（SSL Certificates，产品代码 `cas`）用于 SSL/TLS 证书的申请、签发、上传与统一管理，为 HTTPS 站点和云产品提供证书来源。原生 ROS 两条路径：`ALIYUN::CAS::Order` 向 CA 下单申请新证书，`ALIYUN::CAS::Certificate` 上传已有证书的 PEM 内容与私钥纳管。其他类型以官方 ROS 资源目录为准。

查阅顺序：选型、字段与参数规则、条件与输出写法（含 `Fn::Equals`/`Fn::GetAtt` 最短语法）及下方迁移判断本页已完整，作答这些问题无需再读专题；仅替换更新与退役细节、参数元数据启用、schema 查询回退按需读对应专题；共享 ROS 规范页仅在入口与专题均未覆盖时查阅。

## 核心选型

- **需要新签发证书** → `ALIYUN::CAS::Order`：必填 `CertBrand`、`CertType` 决定 CA 品牌与验证等级，域名数量、服务时长与增值服务按需配置；输出属性名未核实，下游取属性前先确认。枚举与取值见[申请新证书](knowledge://clouds/aliyun/products/cas/certificate-order.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)。
- **已持有 PEM 证书内容与私钥、只需纳管** → `ALIYUN::CAS::Certificate`：上传既有材料、不发起签发。必填 `Cert`、`Key`（PEM 编码）、`Name`（同账号不可重复）；可选 `Lang`、`SourceIp`，五项属性均为 String。唯一已核实输出 `CertId`（证书 ID），输出写法 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}`；下游需要证书 ID 时取该属性，不以 `Ref` 资源自身替代（`Ref` 返回语义未核实）。以上字段依据[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate#concept-xsc-jmm-4fb)；替换更新、退役与元数据等扩展操作按需见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。
- **路径独立**：`Certificate` 的 `Cert`、`Key`、`Name` 由调用方提供（通常 `Ref` 参数），不来自 `Order` 返回值；官方未确认跨资源属性依赖，不得臆造跨资源 `Fn::GetAtt`。确需创建顺序用 `DependsOn`（只表达顺序，不制造数据依赖）。

## 到期换发或更换证书材料的迁移判断

适用于 `ALIYUN::CAS::Certificate` 续期换发、更换证书内容/私钥对；判断链以本节为准，专题只补充 ROS 通用更新与退役细节。

1. **不能原地更新**：`Cert`、`Key`、`Name`、`Lang`、`SourceIp` 全部不允许更新；把 `Cert`/`Key` 改为引用另一个参数同样属属性值变更，也不能改旧资源 `Name` 腾出名称。
2. **复用还是新建**：材料未变且既有证书满足下游需求时复用其 `CertId`、资源保持原样、不重复上传；材料已变则以新逻辑 ID 和同账号不冲突的新 `Name` 新建上传资源（旧证书退役前旧名称仍被占用）。
3. **先切换引用再退役**：新资源创建并确认 `CertId` 输出可用 → 切换栈内引用与 Outputs、栈外写死的 `CertId`（栈外不随栈变化，须单独切换）→ 验证生效后再退役旧证书。
4. **旧证书保护**：先把旧资源 `DeletionPolicy` 设为 `Retain` 并更新栈，再移除其声明与输出引用；`Retain` 只移出栈管理，证书仍在账号内、名称仍占用。`Retain` 在替换更新中是否保护旧证书未核实，选该路径前先确认。

## 关键边界

- 属性平级位于 `Properties` 下、无嵌套对象，不凭字段名或 API/SDK 参数名推断层级；只填业务需要的必填或条件必填属性，不补齐可选默认值。
- 证书内容与私钥经参数注入、不硬编码，私钥参数设 `NoEcho: true` 防回显。
- 参数定义只写调用方明确要求的字段：必填参数不设 `Default`，不添加 `Required` 等未定义字段，也不自行添加 `Description`、`Label` 等未要求的可选字段。参数元数据（`AssociationProperty` 等）仅在调用方明确要求且有已核实取值时添加，否则直接省略，不必为此读专题或共享参数规范页；CAS 无已核实关联取值，确需启用时的查询方法见[上传并纳管已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。
- 按环境跳过创建用资源级 `Condition`，依赖其输出的 Outputs 挂载同一条件，避免条件为假时引用未创建资源；不能省略必填属性表达跳过。开关参数为 String，`AllowedValues` 列出各环境值；条件声明最短写法：`"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<开关参数>"}, "<环境值>"]}}`，第一个操作数为 `Ref` 开关参数、第二个为环境值；调用方要求为每个环境值声明条件时逐项声明（即使暂无资源引用），条件名与操作数顺序以调用方指定为准。
- 调用方明确指定的逻辑 ID、参数名、绑定、条件名与函数写法优先于本页示例：逐资源核对绑定与下游引用，不误用另一资源的输入，不主动删除、改名既有参数与字段。
- 已核实约束可直接离线使用，无需联网复核；取值与输出名须与官方定义逐字一致（大小写、空格、全半角），未确认的输出名不写入 `Fn::GetAtt`。未确认字段按[官方 schema 查询与离线回退](knowledge://clouds/aliyun/products/cas/certificate-upload.md)处理，查不到保持未知、不推断缺失细节。
- 本页约束仅适用于 CAS 资源，不据此删除或改写其他产品的既有资源。

## 相关导航

[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（结构、条件部署、`DependsOn`） · [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、`NoEcho`、参数分组）
