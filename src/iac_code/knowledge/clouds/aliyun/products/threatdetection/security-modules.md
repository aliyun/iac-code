# 开通增值防护模块

返回[云安全中心产品入口](knowledge://clouds/aliyun/products/threatdetection/threatdetection.md)。实例购买与续费见[购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)。约束依据[官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-threatdetection-instance)。

## 何时采用

需要在所选版本之上单独采购云蜜罐、漏洞修复、威胁分析、防勒索、网页防篡改、容器镜像扫描、恶意文件检测、应用防护、安全大屏等增值能力时使用。所有模块属性都位于实例资源 `Properties` 顶层，为平铺 string 字段；官方描述中出现的购买接口参数名（`honeypot_switch`、`sas_cspm_switch`、`vul_switch`、`threat_analysis_switch` 等）对应 ROS 中同名驼峰属性（如 `HoneypotSwitch`），不是额外嵌套层级，不要按 API/SDK 参数名推断 ROS 层级。官方实例定义将模块开关与容量属性标记为允许更新；在既有实例上执行栈更新前，先按[迁移与更新既有云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-migration.md)核对更新边界。

## 开关与数量成对购买

数量/容量属性须先启用对应开关才可购买；区间与步长须同时满足。以下开关字段在官方资源定义约束栏列出 `AllowedValues`；把它们暴露为 ROS 模板参数时应逐字映射，不要漏配、合并值域或改成布尔/整数：

- `HoneypotSwitch`：AllowedValues `"1"` 是 / `"2"` 否。
- `SasCspmSwitch`、`SasSdkSwitch`、`SasWebguardBoolean`、`ThreatAnalysisSwitch`、`VulSwitch`：AllowedValues `"0"` 否 / `"1"` 是。
- `SasSc`（安全大屏）：AllowedValues 为字符串字面量 `"true"` / `"false"`，不是 JSON 布尔。

容量、授权数与扫描次数字段的官方约束栏未列 `AllowedValues`；不要根据区间、步长或描述文本自造参数白名单。

## 受开关控制的模块

- 云蜜罐：`HoneypotSwitch="1"` 时才可购买 `Honeypot`（授权数，区间 [20,500]，20 个起售）。
- 漏洞修复：`VulSwitch="1"` 时才可购买 `VulCount`（修复次数，区间 [20,100000000]）；仅 `VersionCode` 为 `level7` 或 `level10` 时允许购买，其他版本无需单独付费购买。
- 威胁分析：`ThreatAnalysisSwitch="1"` 时才可购买 `ThreatAnalysis`（日志存储容量，区间 [0,9999999999]，步长 10）。
- 恶意文件检测 SDK：`SasSdkSwitch="1"` 时才可购买 `SasSdk`（检测次数，单位万次，区间 [10,9999999999]，步长 10）。
- 云平台配置检查（CSPM）：`SasCspmSwitch="1"` 时才可购买 `SasCspm`（扫描次数，区间 [1000,9999999999]）。官方步长描述同时出现「步长是 100」与「只能填写 10 的倍数」，措辞自相矛盾；填写前以官方资源定义或 `GetResourceType` 核实，不要据此推断唯一校验步长。
- 网页防篡改：`SasWebguardBoolean="1"` 时才可购买 `SasWebguardOrderNum`（防篡改授权数，区间 [0,9999]）。部分 schema 描述文本写作「0 否 / 1 是」，与授权数语义不符，以约束栏区间为准。官方升降配文档要求取消该服务时同时将授权数设为 0 并关闭开关，两者须一起处理（[升降配文档](https://help.aliyun.com/zh/security-center/upgrade-and-downgrade-security-center)）。

## 无配对开关的容量与配额

以下属性按需以 string 写入，区间与步长须同时满足：

- `SasAntiRansomware`：防勒索容量，单位 GB，区间 [0,9999999999]，步长 10。
- `SasSlsStorage`：日志分析存储容量，单位 GB，区间 [0,600000]，步长 10。
- `ContainerImageScan` / `ContainerImageScanNew`：容器镜像安全扫描，均为区间 [0,200000]、步长 20。两字段并存且官方描述一致，差异未获官方说明，选用哪个以用户要求或官方文档核实为准，不要臆断替代关系。
- `RaspCount`：应用防护授权数，区间 [1,100000000]。

## 易错点

- 开关未启用却写对应数量/容量；只写开关不写数量时，不要假定已购买到所需授权数或容量，按官方定义核对。
- 只满足区间不满足步长（如防勒索容量填非 10 的倍数）。
- 在非 `level7` / `level10` 版本上启用 `VulSwitch="1"`。
- 取消网页防篡改时只关闭开关，未同次将 `SasWebguardOrderNum` 设为 `0`。
- 把 `HoneypotSwitch` 按 `0`/`1` 填写，或把 `SasSc` 写成布尔值。
- 按购买 API 的下划线参数名写 ROS 属性，或臆造嵌套结构。
